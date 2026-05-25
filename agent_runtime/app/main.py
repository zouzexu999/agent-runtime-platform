from __future__ import annotations

import os

from fastapi import FastAPI

from agent_runtime.app.api.chat import router as chat_router
from agent_runtime.app.api.health import router as health_router
from agent_runtime.app.api.tickets import router as tickets_router
from agent_runtime.app.storage.db import init_db


def create_app() -> FastAPI:
    app = FastAPI(title="Customer Support Agent Runtime")
    app.state.db = init_db(os.getenv("AGENT_DB_PATH", "agent_runtime.db"))
    app.include_router(health_router)
    app.include_router(chat_router)
    app.include_router(tickets_router)
    return app


app = create_app()
