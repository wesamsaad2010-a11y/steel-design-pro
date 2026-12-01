"""FastAPI application factory.

Run in development:  uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from steel_engine import __version__ as engine_version

from app.api.v1.loads import router as loads_router
from app.api.v1.modelling import router as modelling_router
from app.api.v1.routes import router
from app.config import Settings
from app.db.session import make_engine, session_factory


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    application = FastAPI(
        title="Steel Design Pro API",
        version=engine_version,
        description=(
            "Engineering API for Steel Design Pro. Phase 1: project management. "
            "Analysis and design endpoints arrive in later phases."
        ),
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_methods=["*"],
        allow_headers=["*"],
    )
    engine = make_engine(settings.database_url)
    application.state.session_factory = session_factory(engine)
    application.include_router(router)
    application.include_router(modelling_router)
    application.include_router(loads_router)
    return application


app = create_app()
