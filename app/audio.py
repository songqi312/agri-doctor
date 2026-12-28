"""阿里云百炼语音：ASR 语音识别 + TTS 语音合成（Sambert）。

依赖 Dashscope_API_Key；未配置时接口层返回明确提示，不影响其他模块。
"""

import uuid
from pathlib import Path

from config import ASR_MODEL, TTS_MODEL, BASE_DIR, ConfigError, dashscope_key

AUDIO_DIR = BASE_DIR / "static" / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)


def transcribe(audio_path: str, audio_format: str = "wav", sample_rate: int = 16000) -> str:
    """把上传的音频文件转成文字（Paraformer）。"""
    import dashscope
    from dashscope.audio.asr import Recognition

    key = dashscope_key()
    dashscope.api_key = key

    recognition = Recognition(
        model=ASR_MODEL,
        format=audio_format,
        sample_rate=sample_rate,
        language_hints=["zh", "en"],
        callback=None,
    )
    result = recognition.call(audio_path)
    if result.status_code != 200:
        raise ConfigError(f"语音识别失败：{result.message}")

    sentences = result.get_sentence() or []
    return "".join(s.get("text", "") for s in sentences).strip()


def synthesize(text: str) -> str:
    """文本合成语音，返回前端可访问的 mp3 地址。"""
    import dashscope
    from dashscope.audio.tts import SpeechSynthesizer

    dashscope.api_key = dashscope_key()

    result = SpeechSynthesizer.call(
        model=TTS_MODEL,
        text=text,
        sample_rate=48000,
        format="mp3",
    )
    audio_data = result.get_audio_data()
    if not audio_data:
        raise ConfigError(f"语音合成失败：{result.get_response()}")

    file_name = f"tts_{uuid.uuid4().hex}.mp3"
    (AUDIO_DIR / file_name).write_bytes(audio_data)
    return f"/static/audio/{file_name}"
