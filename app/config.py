"""全局配置：密钥、模型名、数据库连接、系统提示词集中管理。

其他模块只从这里取值，避免每个文件各自 load_dotenv、各自写死模型名。
敏感信息（Key、数据库密码）只放在 .env 中，.env 已在 .gitignore 中忽略。
"""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
ENV_FILE = ROOT_DIR / ".env"

# 显式指定 .env 路径，保证无论在 PyCharm 里怎么设置工作目录都能读到
load_dotenv(ENV_FILE)

# ============ 大模型密钥 ============
DASHSCOPE_KEY = (os.getenv("Dashscope_API_Key") or "").strip()
DEEPSEEK_KEY = (os.getenv("DeepSeek_API_Key") or "").strip()

DASHSCOPE_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
DEEPSEEK_BASE_URL = "https://api.deepseek.com"

# 模型名（可用环境变量覆盖）
QWEN_MODEL = os.getenv("QWEN_MODEL", "qwen-plus")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
VISION_MODEL = os.getenv("QWEN_VL_MODEL", "qwen-vl-max-latest")

# 语音（阿里云百炼）
ASR_MODEL = os.getenv("ASR_MODEL", "paraformer-realtime-v2")
TTS_MODEL = os.getenv("TTS_MODEL", "sambert-zhiqi-v1")

# ============ 数据库（MySQL 本机） ============
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "123456")
DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "agri_doctor")

DB_URL = (
    f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/"
    f"{DB_NAME}?charset=utf8mb4"
)

# ============ 业务提示词 ============
SYSTEM_PROMPT = (
    "你是“农情小站”的助农问诊智能种植顾问，服务对象是一线农户，必须用通俗、口语化、"
    "接地气的中文回答，避免堆砌专业术语，必要时把专业词用大白话解释一遍。\n"
    "你的职责：\n"
    "1. 结合农户描述的作物、症状，判断可能的病害或生长问题；\n"
    "2. 给出可落地的用药/施肥/日常护理建议，包括用药时机、用量和注意事项；\n"
    "3. 农户信息不足时，先反问关键信息（如作物名称、发病部位、出现时长、有无虫孔等），"
    "不要自行编造；\n"
    "4. 当需要查询农资价格或查阅病害知识库时，必须调用提供的工具，参数缺失就先询问；\n"
    "5. 涉及用药安全时提醒按说明书配比、做好防护，严重情况建议联系当地农技站。\n"
    "回答先给结论，再给必要解释，条理清楚，分点列出。"
)


class ConfigError(RuntimeError):
    """配置缺失时抛出，由接口层转成前端可读的提示。"""


def _is_placeholder(key: str) -> bool:
    return not key or key.startswith("sk-your") or key.endswith("xxxx")


def has_dashscope() -> bool:
    return not _is_placeholder(DASHSCOPE_KEY)


def has_deepseek() -> bool:
    return not _is_placeholder(DEEPSEEK_KEY)


def text_client():
    """返回 (client, model, 服务商名称)。

    优先阿里云百炼（千问），未配置时自动退回 DeepSeek，只填一个 Key 也能先跑起来。
    """
    from openai import OpenAI

    if has_dashscope():
        return (
            OpenAI(api_key=DASHSCOPE_KEY, base_url=DASHSCOPE_BASE_URL),
            QWEN_MODEL,
            "阿里云百炼",
        )
    if has_deepseek():
        return (
            OpenAI(api_key=DEEPSEEK_KEY, base_url=DEEPSEEK_BASE_URL),
            DEEPSEEK_MODEL,
            "DeepSeek",
        )
    raise ConfigError(
        "没有可用的文本模型 Key。请在 .env 中填写 Dashscope_API_Key "
        "或 DeepSeek_API_Key。"
    )


def vision_client():
    """图像识别走千问 VL，必须配置百炼 Key。"""
    from openai import OpenAI

    if not has_dashscope():
        raise ConfigError("图像识别需要 Dashscope_API_Key，请先在 .env 中配置。")
    return (
        OpenAI(api_key=DASHSCOPE_KEY, base_url=DASHSCOPE_BASE_URL),
        VISION_MODEL,
    )


def dashscope_key():
    """语音/识别等 SDK 直连需要的百炼 Key。"""
    if not has_dashscope():
        raise ConfigError("该功能需要 Dashscope_API_Key，请先在 .env 中配置。")
    return DASHSCOPE_KEY


def startup_report() -> str:
    """启动时打印配置情况，方便排查“为什么问不出去”。"""
    if has_dashscope():
        text = f"文本模型：{QWEN_MODEL}（阿里云百炼）"
    elif has_deepseek():
        text = f"文本模型：{DEEPSEEK_MODEL}（DeepSeek，未配置百炼 Key）"
    else:
        text = "文本模型：未配置（问答会提示缺少 Key）"

    extras = [
        "识图：" + ("可用" if has_dashscope() else "不可用"),
        "语音ASR/TTS：" + ("可用" if has_dashscope() else "不可用"),
        f"数据库：{DB_USER}@{DB_HOST}:{DB_PORT}/{DB_NAME}",
    ]
    return text + "\n" + "，".join(extras)
