"""Point d'entrée de GAYB CORE ENGINE.

Lancement :
    uvicorn gayb.main:app --host 127.0.0.1 --port 8741
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from gayb import __version__, config
from gayb.api import (
    accounting_api,
    chat,
    memory_api,
    models_api,
    system_api,
    tasks_api,
    tools_api,
    vision_api,
    voice_api,
    web_api,
)
from gayb.logging_setup import setup_logging
from gayb.runtime import get_runtime


def create_app() -> FastAPI:
    config.ensure_data_dir()
    setup_logging()
    app = FastAPI(
        title="GAYB CORE",
        version=__version__,
        description="Moteur central de l'assistant GAYB AI (local-first, offline-first).",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(system_api.router)
    app.include_router(chat.router)
    app.include_router(memory_api.router)
    app.include_router(models_api.router)
    app.include_router(tools_api.router)
    app.include_router(accounting_api.router)
    app.include_router(voice_api.router)
    app.include_router(vision_api.router)
    app.include_router(tasks_api.router)
    app.include_router(web_api.router)

    @app.on_event("startup")
    async def startup() -> None:
        get_runtime()

    return app


app = create_app()
