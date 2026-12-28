"""大模型调用封装：文本对话、千问 VL 图像识别。"""

from config import ConfigError, SYSTEM_PROMPT, vision_client


def vision_diagnose(image_url: str, prompt: str) -> str:
    """调用千问 VL 识别叶片/作物图片，返回识别到的病害症状描述。

    image_url 为 data URL（data:image/jpeg;base64,xxxx）。
    """
    try:
        client, model = vision_client()
    except ConfigError as exc:
        raise ConfigError(str(exc))

    messages = [
        {"role": "system", "content": "你是农业病害识别助手，只根据图片如实描述可见的病斑、"
         "颜色、虫孔、萎蔫等症状，不要编造图片里看不到的内容。"},
        {
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": image_url}},
                {"type": "text", "text": prompt or "请识别这张作物叶片图片中的病害症状。"},
            ],
        },
    ]

    completion = client.chat.completions.create(
        model=model,
        messages=messages,
        stream=False,
    )
    return completion.choices[0].message.content.strip() or "（未识别到明确症状）"


def build_system_prompt() -> str:
    return SYSTEM_PROMPT
