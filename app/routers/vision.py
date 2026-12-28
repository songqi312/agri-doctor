"""视觉路由：叶片病害识别（千问 VL）+ 图片上传 + 诊断记录入库。"""

import base64
import re
import uuid
from pathlib import Path

from fastapi import APIRouter, Body, Depends, UploadFile, File
from fastapi.responses import JSONResponse
from sqlmodel import Session

from config import BASE_DIR, ConfigError, text_client
from database import SessionLocal, get_session
from llm import vision_diagnose
from models import Consult, Diagnosis
from schemas import DiagnoseRequest

vision = APIRouter()

UPLOAD_DIR = BASE_DIR / "static" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


KNOWN_DISEASES = [
    "靶斑病", "霜霉病", "白粉病", "炭疽病", "灰霉病", "角斑病", "叶斑病",
    "枯萎病", "病毒病", "疫病", "猝倒病", "立枯病", "根腐病", "褐斑病",
    "叶枯病", "锈病", "稻瘟病", "穗颈瘟", "叶瘟",
]


def _extract_disease_name(*texts: str) -> str:
    """从症状/方案里提取常见病害名，提取不到时返回待诊断。"""
    for text in texts:
        if not text:
            continue
        for disease in KNOWN_DISEASES:
            if disease in text:
                return disease
        match = re.search(r"[一-龥A-Za-z0-9·]{2,8}病", text)
        if match:
            return match.group(0)[:50]
    return "待诊断"


def _persist_image(image: str) -> str:
    """把 data URL 图片落盘到静态目录，数据库只保存相对访问地址。

    已有的 http/https/静态相对地址直接原样返回，避免把超大 base64 写进 Text 字段。
    """
    if not image:
        return image
    if image.startswith(("http://", "https://", "/static/")):
        return image

    match = re.match(r"^data:(image/[a-zA-Z0-9.+-]+);base64,(.*)$", image, re.S)
    if not match:
        raise ValueError("图片格式必须是 data:image/...;base64,... 形式")

    mime = match.group(1).lower()
    suffix_map = {
        "image/jpeg": ".jpg",
        "image/jpg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
        "image/bmp": ".bmp",
    }
    suffix = suffix_map.get(mime)
    if not suffix:
        raise ValueError("仅支持 jpg/png/webp/bmp 图片")

    raw = base64.b64decode(match.group(2))
    file_name = f"{uuid.uuid4().hex}{suffix}"
    (UPLOAD_DIR / file_name).write_bytes(raw)
    return f"/static/uploads/{file_name}"


@vision.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    """上传图片文件，返回可访问的静态地址。"""
    suffix = Path(file.filename or "img.jpg").suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}:
        return JSONResponse({"message": "failed", "error": "仅支持 jpg/png/webp/bmp 图片。"}, status_code=400)

    file_name = f"{uuid.uuid4().hex}{suffix}"
    content = await file.read()
    (UPLOAD_DIR / file_name).write_bytes(content)
    return {"message": "successful", "image_url": f"/static/uploads/{file_name}"}


@vision.post("/diagnose")
def diagnose(data: DiagnoseRequest = Body(...), session: Session = Depends(get_session)):
    if not data.image:
        return JSONResponse({"message": "failed", "error": "没有收到图片。"}, status_code=400)

    # 1) 千问 VL 识别叶片症状
    try:
        symptoms = vision_diagnose(data.image, data.content)
    except ConfigError as exc:
        return JSONResponse({"message": "failed", "error": str(exc)}, status_code=503)
    except Exception as exc:
        return JSONResponse({"message": "failed", "error": f"识图失败：{exc}"}, status_code=502)

    # 2) 图片落盘：数据库只存静态相对地址，不保存超大 base64
    try:
        image_url = _persist_image(data.image)
    except ValueError as exc:
        return JSONResponse({"message": "failed", "error": str(exc)}, status_code=400)
    except Exception as exc:
        return JSONResponse({"message": "failed", "error": f"图片保存失败：{exc}"}, status_code=500)

    # 3) 文本模型结合识别结果给出诊断与用药/护理方案
    try:
        client, model, _ = text_client()
        user_prompt = (
            f"作物：{data.crop or '未知'}\n"
            f"图片中识别到的症状：{symptoms}\n"
            f"农户补充描述：{data.content or '无'}\n"
            "请判断最可能的病害（给出病害名），并分点给出用药、施肥和日常护理建议，"
            "最后提醒用药安全注意事项。"
        )
        completion = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "你是助农问诊种植顾问，回答通俗、可落地。"},
                {"role": "user", "content": user_prompt},
            ],
            stream=False,
        )
        plan = completion.choices[0].message.content.strip() or "（暂未生成方案）"

        # 4) 入库：问诊记录 + 诊断记录
        disease_name = _extract_disease_name(plan, symptoms)
        with SessionLocal() as db:
            consult = Consult(
                crop=data.crop,
                question=data.content or "（图片上传问诊）",
                image_url=image_url,
                reply=plan,
                status="diagnosed",
            )
            db.add(consult)
            db.commit()
            db.refresh(consult)

            diagnosis = Diagnosis(
                consult_id=consult.consult_id,
                disease_name=disease_name,
                crop=data.crop,
                symptoms=symptoms,
                diagnosis=plan,
                treatment=plan,
                image_url=image_url,
            )
            db.add(diagnosis)
            db.commit()

        return {
            "message": "successful",
            "symptoms": symptoms,
            "disease_name": disease_name,
            "treatment": plan,
            "consult_id": consult.consult_id,
        }
    except ConfigError as exc:
        return JSONResponse({"message": "failed", "error": str(exc)}, status_code=503)
    except Exception as exc:
        import traceback
        traceback.print_exc()
        return JSONResponse(
            {"message": "failed", "error": f"诊断或入库失败：{exc}"},
            status_code=500,
        )
