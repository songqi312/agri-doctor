"""对话路由：流式多轮问答 + Function Calling + 知识库检索 + 问诊记录入库。"""

import json
from typing import Any, Dict, List

from fastapi import APIRouter, Body, Depends
from fastapi.responses import StreamingResponse
from sqlmodel import Session

from config import SYSTEM_PROMPT, ConfigError, text_client
from database import SessionLocal, get_session
from knowledge import retrieve
from models import Consult
from schemas import AskRequest
from tools import TOOLS, run_tool

chat = APIRouter()

MAX_HISTORY = 20
MAX_TOOL_ROUNDS = 3

# 以 session_id 为键保存各自的对话历史
_sessions: Dict[str, List[Dict[str, Any]]] = {}


def _history(session_id: str) -> List[Dict[str, Any]]:
    return _sessions.setdefault(
        session_id, [{"role": "system", "content": SYSTEM_PROMPT}]
    )


def _trim(messages: List[Dict[str, Any]]) -> None:
    if len(messages) <= MAX_HISTORY + 1:
        return
    tail = messages[-MAX_HISTORY:]
    while tail and tail[0]["role"] != "user":
        tail.pop(0)
    messages[1:] = tail


def _event(payload: Dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False) + "\n"


def _error_stream(text: str) -> StreamingResponse:
    def generate():
        yield _event({"content": text})

    return StreamingResponse(generate(), media_type="text/event-stream")


def _save_consult(question: str, crop: str | None, image_url: str | None,
                  reply: str, status: str = "answered") -> None:
    """把问诊记录写入 MySQL（生成器内用独立 Session，避免请求 Session 提前关闭）。"""
    with SessionLocal() as session:
        record = Consult(
            crop=crop,
            question=question,
            image_url=image_url,
            reply=reply,
            status=status,
        )
        session.add(record)
        session.commit()


@chat.post("/stream")
def stream(data: AskRequest = Body(...), session: Session = Depends(get_session)):
    question = (data.content or "").strip()
    session_id = data.session_id or "default"

    if not question:
        return _error_stream("问题不能为空。")

    try:
        client, model, _provider = text_client()
    except ConfigError as exc:
        return _error_stream(str(exc))

    messages = _history(session_id)

    # 知识库检索：命中的条目拼进用户上下文，作为轻量 RAG
    knowledge_block = retrieve(session, question, crop=data.crop)
    user_content = question
    if knowledge_block:
        user_content += "\n\n" + knowledge_block
    if data.image_url:
        user_content += f"\n（农户上传了一张图片：{data.image_url}）"

    messages.append({"role": "user", "content": user_content})
    _trim(messages)

    def stream_chat():
        reply = ""
        streamed = ""
        try:
            for _round in range(MAX_TOOL_ROUNDS):
                completion = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    tools=TOOLS,
                    stream=True,
                )

                pending: Dict[int, Dict[str, Any]] = {}
                round_text = ""

                for chunk in completion:
                    if not chunk.choices:
                        continue
                    delta = chunk.choices[0].delta

                    if delta.content:
                        round_text += delta.content
                        streamed += delta.content
                        yield _event({"content": delta.content})

                    for tc in delta.tool_calls or []:
                        slot = pending.setdefault(
                            tc.index, {"id": "", "name": "", "arguments": ""}
                        )
                        if tc.id:
                            slot["id"] = tc.id
                        if tc.function:
                            if tc.function.name:
                                slot["name"] = tc.function.name
                            if tc.function.arguments:
                                slot["arguments"] += tc.function.arguments

                if pending:
                    tool_calls = [
                        {
                            "id": slot["id"] or f"call_{idx}",
                            "type": "function",
                            "function": {
                                "name": slot["name"],
                                "arguments": slot["arguments"] or "{}",
                            },
                        }
                        for idx, slot in sorted(pending.items())
                    ]
                    messages.append(
                        {"role": "assistant", "content": round_text, "tool_calls": tool_calls}
                    )

                    for tc in tool_calls:
                        yield _event({"status": f"正在调用工具：{tc['function']['name']}…"})
                        result = run_tool(tc["function"]["name"], tc["function"]["arguments"])
                        messages.append(
                            {"role": "tool", "tool_call_id": tc["id"], "content": result}
                        )
                    yield _event({"status": ""})
                    continue

                reply = streamed
                break
            else:
                yield _event({"content": "\n（已达到工具调用上限，请补充信息后重试。）"})
                reply = streamed
        except Exception as exc:  # 网络/模型异常，转成前端可读提示
            yield _event({"content": f"\n[请求失败] {exc}"})
            reply = streamed
        finally:
            if reply:
                messages.append({"role": "assistant", "content": reply})
                try:
                    _save_consult(question, data.crop, data.image_url, reply)
                except Exception as exc:
                    yield _event({"status": f"（记录入库失败：{exc}）"})
            elif len(messages) > 1 and messages[-1]["role"] == "user":
                messages.pop()

    return StreamingResponse(stream_chat(), media_type="text/event-stream")


@chat.post("/reset")
def reset(data: dict = Body(default={})):
    _sessions.pop(str(data.get("session_id") or "default"), None)
    return {"message": "successful"}
