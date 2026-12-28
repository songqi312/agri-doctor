"""Function Calling 工具：声明 + 实际实现。

工具 1：查询农资参考价格（查本地 agri_price 表）
工具 2：检索病害知识库（查 knowledge 表，供模型参考防治建议）
"""

from sqlmodel import Session

from models import AgriPrice, Knowledge


# ============ 工具实现 ============

def get_agri_price(keyword: str, category: str | None = None, region: str | None = None) -> str:
    """按名称/关键词查询农资参考价格，可按品类、地区过滤。"""
    from database import SessionLocal

    category_alias = {
        "农药": ["杀菌剂", "杀虫剂"],
        "杀菌剂": ["杀菌剂"],
        "杀虫剂": ["杀虫剂"],
        "肥料": ["叶面肥", "复合肥"],
        "化肥": ["叶面肥", "复合肥"],
        "叶面肥": ["叶面肥"],
        "复合肥": ["复合肥"],
        "种子": ["种子"],
        "农具": ["农具"],
    }

    with SessionLocal() as session:
        rows = session.query(AgriPrice).all()

        if category:
            allowed = category_alias.get(category.strip())
            if allowed:
                rows = [p for p in rows if p.category in allowed]
            else:
                rows = [p for p in rows if category in (p.category or "")]
        if region:
            rows = [p for p in rows if region in (p.region or "")]

        matched = [
            p for p in rows
            if keyword and (keyword in (p.name or "") or keyword in (p.spec or ""))
        ]
        # 关键词为空时返回该品类前若干条
        if not matched:
            matched = rows[:10]

        if not matched:
            return f"本地农资价格库中未查到与“{keyword}”相关的记录。"

        lines = []
        for p in matched:
            price = f"{p.price:g}" if p.price is not None else "面议"
            lines.append(
                f"- {p.category}｜{p.name}"
                + (f"（{p.spec}）" if p.spec else "")
                + f"：{price} {p.unit or ''}".strip()
                + (f"（{p.region}）" if p.region else "")
            )
        return "参考价格如下：\n" + "\n".join(lines)


def search_disease_knowledge(disease_name: str, crop: str | None = None) -> str:
    """检索病害知识库，返回症状、原因与防治方案。"""
    from database import SessionLocal

    with SessionLocal() as session:
        query = session.query(Knowledge)
        if crop:
            query = query.filter(Knowledge.crop.like(f"%{crop}%"))
        rows = query.all()
        matched = [
            k for k in rows
            if disease_name and (
                disease_name in (k.disease_name or "")
                or disease_name in (k.keywords or "")
                or disease_name in (k.symptoms or "")
            )
        ]
        if not matched:
            matched = rows[:5]

        if not matched:
            return "知识库中暂未检索到相关病害条目。"

        blocks = []
        for k in matched:
            blocks.append(
                f"【{k.disease_name}】症状：{k.symptoms or '—'}；"
                f"原因：{k.cause or '—'}；防治：{k.prevention or '—'}"
            )
        return "\n".join(blocks)


# ============ 工具声明（供模型阅读） ============

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_agri_price",
            "description": "查询本地农资（农药、化肥、种子、农具）的参考价格。"
            "当农户询问某种农资多少钱、哪个划算、本地价格时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {
                        "type": "string",
                        "description": "农资名称或关键词，如：蚜虫药、复合肥、玉米种",
                    },
                    "category": {
                        "type": "string",
                        "description": "品类：农药/化肥/种子/农具，可选",
                    },
                    "region": {
                        "type": "string",
                        "description": "地区/区县名称，可选",
                    },
                },
                "required": ["keyword"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_disease_knowledge",
            "description": "按病害名称或症状检索病害知识库，获取发病原因与防治用药方案。"
            "当需要确认某种病害的标准防治建议时调用。",
            "parameters": {
                "type": "object",
                "properties": {
                    "disease_name": {
                        "type": "string",
                        "description": "病害名称或关键症状，如：霜霉病、叶斑、烂根",
                    },
                    "crop": {
                        "type": "string",
                        "description": "作物名称，如：黄瓜、水稻、番茄，可选",
                    },
                },
                "required": ["disease_name"],
            },
        },
    },
]

AVAILABLE_FUNCTIONS = {
    "get_agri_price": get_agri_price,
    "search_disease_knowledge": search_disease_knowledge,
}


def run_tool(name: str, arguments: str) -> str:
    """按名字分发执行工具，异常转成文本交回模型，不让请求崩掉。"""
    import json

    func = AVAILABLE_FUNCTIONS.get(name)
    if func is None:
        return f"函数 {name} 不存在。"
    try:
        args = json.loads(arguments or "{}")
    except json.JSONDecodeError as exc:
        return f"函数 {name} 参数不是合法 JSON：{exc}"
    if not isinstance(args, dict):
        return f"函数 {name} 参数格式不正确。"
    try:
        return str(func(**args))
    except Exception as exc:  # 参数错误、查询异常等
        return f"函数 {name} 执行失败：{exc}"
