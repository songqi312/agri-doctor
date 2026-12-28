"""助农问诊智能种植顾问 —— FastAPI 入口。

在 PyCharm 中直接右键运行本文件，浏览器打开 http://127.0.0.1:8000/ 即可使用。
"""

import argparse
import socket
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from config import startup_report  # noqa: E402


def _build_app():
    from fastapi import FastAPI, Request
    from fastapi.responses import JSONResponse
    from fastapi.staticfiles import StaticFiles
    from fastapi.templating import Jinja2Templates

    from routers.audio import audio_router
    from routers.chat import chat
    from routers.records import records
    from routers.vision import vision

    app = FastAPI(title="助农问诊智能种植顾问")
    app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
    templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

    app.include_router(chat)
    app.include_router(vision)
    app.include_router(audio_router)
    app.include_router(records)

    @app.get("/")
    def index(request: Request):
        return templates.TemplateResponse(request=request, name="index.html")

    @app.get("/health")
    def health():
        from config import has_dashscope, has_deepseek

        return JSONResponse(
            {
                "status": "ok",
                "text_model": "dashscope" if has_dashscope() else (
                    "deepseek" if has_deepseek() else "none"
                ),
                "vision": has_dashscope(),
                "audio": has_dashscope(),
            }
        )

    return app


def _free_port(host: str, port: int, attempts: int = 10) -> int:
    for offset in range(attempts):
        candidate = port + offset
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind((host, candidate))
            except OSError:
                continue
        return candidate
    return port


def run_web(host: str, port: int):
    import uvicorn

    from database import init_db

    init_db()  # 建库建表
    app = _build_app()
    port = _free_port(host, port)
    print("=" * 56)
    print(startup_report())
    print(f"问诊页面：http://{host}:{port}/   （Ctrl+C 停止）")
    print("=" * 56)
    uvicorn.run(app, host=host, port=port, log_level="warning")


def main():
    parser = argparse.ArgumentParser(description="助农问诊智能种植顾问")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    run_web(args.host, args.port)


if __name__ == "__main__":
    main()
