"""FastAPI application factory for the hub agent.

On startup it initializes the database and auto-discovers modules; the run manager owns live runs.
The REST + WebSocket surface under ``/api`` is the clean boundary that lets the same UI later be
served remotely while a thin local agent bridges to hardware.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from hub.api import boards, captures, comparisons, measurements, modules, runs
from hub.config import settings
from hub.core.registry import ModuleRegistry
from hub.core.run_manager import RunManager
from hub.data.db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    registry = ModuleRegistry()
    registry.discover()
    app.state.registry = registry
    app.state.run_manager = RunManager(registry)
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="Tool Connector Hub", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    for router in (
        modules.router,
        runs.router,
        captures.router,
        boards.router,
        measurements.router,
        comparisons.router,
    ):
        app.include_router(router, prefix="/api")

    @app.get("/api/health")
    def health():
        return {"status": "ok", "modules": len(app.state.registry)}

    return app


app = create_app()
