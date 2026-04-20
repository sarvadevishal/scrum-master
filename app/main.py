"""FastAPI app factory — mounts routers and static frontend."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.config import settings
from app.core.errors import install_handlers
from app.routers import dashboard, export, goals, history, ingest, reports
from app.routers import settings as settings_router
from app.schemas import HealthOut

STATIC_DIR = Path(__file__).parent / "static"


def create_app() -> FastAPI:
    app = FastAPI(
        title="Scrum Master Executive Intelligence",
        version=__version__,
        docs_url="/api/docs",
        redoc_url=None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    install_handlers(app)

    app.include_router(ingest.router)
    app.include_router(dashboard.router)
    app.include_router(reports.router)
    app.include_router(goals.router)
    app.include_router(history.router)
    app.include_router(export.router)
    app.include_router(settings_router.router)

    @app.get("/api/health", response_model=HealthOut, tags=["health"])
    def health() -> HealthOut:
        return HealthOut(
            ok=True,
            mode="ai" if settings.ai_mode else "fallback",
            version=__version__,
        )

    # Static frontend
    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

        @app.get("/", include_in_schema=False)
        def root() -> FileResponse:
            return FileResponse(STATIC_DIR / "index.html")

    return app


app = create_app()
