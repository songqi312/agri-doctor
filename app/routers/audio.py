"""语音路由：ASR 语音输入识别 + TTS 语音合成朗读。"""

import uuid
from pathlib import Path

from fastapi import APIRouter, Body, File, UploadFile
from fastapi.responses import JSONResponse

from audio import synthesize, transcribe
from config import BASE_DIR, ConfigError
from schemas import AudioText

audio_router = APIRouter()

_AUDIO_DIR = BASE_DIR / "static" / "audio"
_AUDIO_DIR.mkdir(parents=True, exist_ok=True)

_FORMAT_MAP = {
    "wav": "wav", "mp3": "mp3", "m4a": "m4a", "ogg": "ogg", "webm": "webm",
}


@audio_router.post("/asr")
async def asr(file: UploadFile = File(...)):
    """上传录音，返回识别出的文字。"""
    suffix = Path(file.filename or "audio.wav").suffix.lower().lstrip(".")
    audio_format = _FORMAT_MAP.get(suffix, "wav")

    data = await file.read()
    tmp_path = _AUDIO_DIR / f"asr_{uuid.uuid4().hex}.{suffix or 'wav'}"
    tmp_path.write_bytes(data)

    try:
        text = transcribe(str(tmp_path), audio_format=audio_format)
    except ConfigError as exc:
        return JSONResponse({"message": "failed", "error": str(exc)}, status_code=503)
    except Exception as exc:
        return JSONResponse({"message": "failed", "error": f"语音识别失败：{exc}"}, status_code=502)
    finally:
        # 临时录音用完即删，避免占用磁盘
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)

    return {"message": "successful", "text": text}


@audio_router.post("/tts")
def tts(data: AudioText = Body(...)):
    """把文本合成为语音，返回 mp3 地址供前端播放。"""
    try:
        audio_url = synthesize(data.text)
    except ConfigError as exc:
        return JSONResponse({"message": "failed", "error": str(exc)}, status_code=503)
    except Exception as exc:
        return JSONResponse({"message": "failed", "error": f"语音合成失败：{exc}"}, status_code=502)

    return {"message": "successful", "audio_url": audio_url}
