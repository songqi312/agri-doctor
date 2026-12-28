"""病害知识库检索（轻量 RAG）：按关键词相似度从 Knowledge 表召回相关条目。

演示阶段用关键词重叠打分，不依赖向量数据库；后续可替换为 embedding + 向量检索。
"""

from sqlmodel import Session

from models import Knowledge


def _score(text: str, query: str) -> int:
    """关键词重叠打分：命中的关键词越多得分越高。"""
    if not text:
        return 0
    text_lower = text.lower()
    keywords = [w for w in query.replace("，", " ").replace("、", " ").split() if w]
    score = 0
    for kw in keywords:
        if kw and kw.lower() in text_lower:
            score += len(kw)
    # 单字兜底：常见症状词直接包含也算分
    for ch in query:
        if ch.strip() and ch in text:
            score += 1
    return score


def retrieve(session: Session, query: str, crop: str | None = None, top_k: int = 3) -> str:
    """召回与问题最相关的病害条目，拼成可供模型参考的文本块。"""
    if not query.strip():
        return ""

    rows = session.query(Knowledge).all()
    scored: list[tuple[int, Knowledge]] = []
    for row in rows:
        haystack = " ".join(
            [row.disease_name or "", row.keywords or "", row.symptoms or "", row.cause or ""]
        )
        score = _score(haystack, query)
        if crop and row.crop and crop in (row.crop or ""):
            score += 3
        if score > 0:
            scored.append((score, row))

    scored.sort(key=lambda x: x[0], reverse=True)
    top = [r for _, r in scored[:top_k]]
    if not top:
        return ""

    blocks = []
    for row in top:
        blocks.append(
            f"【病害】{row.disease_name}"
            + (f"（作物：{row.crop}）" if row.crop else "")
            + f"\n症状：{row.symptoms or '—'}"
            + f"\n发病原因：{row.cause or '—'}"
            + f"\n防治方案：{row.prevention or '—'}"
        )
    return "以下是知识库中可参考的资料，请结合资料回答：\n" + "\n\n".join(blocks)
