"""FastAPI application factory.

Run in development:  uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from steel_engine import __version__ as engine_version

from app.api.v1.analysis import router as analysis_router
from app.api.v1.coldformed import router as coldformed_router
from app.api.v1.connections import router as connections_router
from app.api.v1.design import router as design_router
from app.api.v1.drawings import router as drawings_router
from app.api.v1.loads import router as loads_router
from app.api.v1.modelling import router as modelling_router
from app.api.v1.reports import router as reports_router
from app.api.v1.routes import router
from app.config import Settings
from app.db.session import make_engine, session_factory


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    application = FastAPI(
        title="Steel Design Pro API",
        version=engine_version,
        description=(
            "Engineering API for Steel Design Pro: projects, structural model, loads "
            "(ASCE 7-22), analysis and member design (AISC 360-22)."
        ),
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=[
            "Content-Disposition",
            "X-Sheet-Count",
            "X-Report-Pages",
            "X-Report-Status",
            "X-Report-Items",
            "X-Report-Fails",
            "X-Report-Max-Ratio",
        ],
    )
    # Analysis results are large JSON documents; compress them.
    application.add_middleware(GZipMiddleware, minimum_size=2000)
    engine = make_engine(settings.database_url)
    application.state.session_factory = session_factory(engine)
    application.include_router(router)
    application.include_router(modelling_router)
    application.include_router(loads_router)
    application.include_router(analysis_router)
    application.include_router(design_router)
    application.include_router(coldformed_router)
    application.include_router(connections_router)
    application.include_router(drawings_router)
    application.include_router(reports_router)
    return application


app = create_app()
