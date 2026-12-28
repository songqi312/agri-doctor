"""阿里云百炼语音：ASR 语音识别 + TTS 语音合成（Sambert）。

依赖 Dashscope_API_Key；未配置时接口层返回明确提示，不影响其他模块。
"""

import subprocess
import uuid
from pathlib import Path

from config import ASR_MODEL, TTS_MODEL, BASE_DIR, ConfigError, dashscope_key

AUDIO_DIR = BASE_DIR / "static" / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

# Paraformer 实时识别不接受 WebM 封装；浏览器录音常见 webm/opus，先统一转成 16k 单声道 WAV。
_CONVERT_TO_WAV = {"webm", "m4a", "aac", "mp4", "mov", "mkv"}
_CONVERTED_SAMPLE_RATE = 16000


def _ffmpeg_exe() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def _convert_to_wav(source_path: Path) -> Path:
    """把浏览器录音转换为 Paraformer 可识别的 PCM WAV。"""
    out_path = AUDIO_DIR / f"asr_wav_{uuid.uuid4().hex}.wav"
    command = [
        _ffmpeg_exe(),
        "-y",
        "-i",
        str(source_path),
        "-ar",
        str(_CONVERTED_SAMPLE_RATE),
        "-ac",
        "1",
        "-c:a",
        "pcm_s16le",
        str(out_path),
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0 or not out_path.exists():
        out_path.unlink(missing_ok=True)
        detail = (result.stderr or result.stdout or "FFmpeg 转码失败").strip()
        raise ConfigError(f"录音格式转换失败：{detail[-300:]}")
    return out_path


def _asr_error_detail(result: object) -> str:
    status_code = getattr(result, "status_code", None)
    code = getattr(result, "code", None)
    message = getattr(result, "message", None)
    output = getattr(result, "output", None)
    request_id = getattr(result, "request_id", None)
    parts = [f"status={status_code}"]
    if code:
        parts.append(f"code={code}")
    if message:
        parts.append(f"message={message}")
    if output:
        parts.append(f"output={output}")
    if request_id:
        parts.append(f"request_id={request_id}")
    return "，".join(parts)


def transcribe(audio_path: str, audio_format: str = "wav", sample_rate: int = 48000) -> str:
    """把上传的音频文件转成文字（Paraformer）。"""
    import dashscope
    from dashscope.audio.asr import Recognition

    key = dashscope_key()
    dashscope.api_key = key

    source = Path(audio_path)
    converted_path: Path | None = None
    try:
        if audio_format in _CONVERT_TO_WAV:
            converted_path = _convert_to_wav(source)
            recognize_path = converted_path
            recognize_format = "wav"
            recognize_sample_rate = _CONVERTED_SAMPLE_RATE
        else:
            recognize_path = source
            recognize_format = audio_format
            recognize_sample_rate = sample_rate

        recognition = Recognition(
            model=ASR_MODEL,
            format=recognize_format,
            sample_rate=recognize_sample_rate,
            language_hints=["zh", "en"],
            callback=None,
        )
        result = recognition.call(str(recognize_path))
        if result.status_code != 200:
            raise ConfigError(f"语音识别失败：{_asr_error_detail(result)}")

        sentences = result.get_sentence() or []
        return "".join(s.get("text", "") for s in sentences).strip()
    finally:
        if converted_path and converted_path.exists():
            converted_path.unlink(missing_ok=True)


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
