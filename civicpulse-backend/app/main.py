from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import ai, analytics, auth, grievances, health, officers
from app.core.config import get_settings, setup_logging
from app.db.init_db import init_database
from app.db.seed import seed_demo_data
from app.db.session import DB_BACKEND_MODE, SessionLocal

logger = setup_logging()


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("Starting CivicPulse AI backend (database mode: %s)", DB_BACKEND_MODE)
    try:
        init_database()
        db = SessionLocal()
        try:
            counts = seed_demo_data(db, reset=False)
            logger.info("Database ready: %s", counts)
        finally:
            db.close()
    except Exception as exc:
        logger.warning("Startup DB initialization skipped or failed: %s", exc)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description=(
            "AI-Powered Citizen Grievance Analysis and Community Intelligence Platform "
            "(HackNorth VIT 2026 | Team DevNova)."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.mount("/uploads", StaticFiles(directory=str(settings.upload_dir)), name="uploads")

    api_prefix = "/api/v1"
    app.include_router(health.router, prefix=api_prefix)
    app.include_router(auth.router, prefix=api_prefix)
    app.include_router(grievances.router, prefix=api_prefix)
    app.include_router(ai.router, prefix=api_prefix)
    app.include_router(analytics.router, prefix=api_prefix)
    app.include_router(officers.router, prefix=api_prefix)

    return app


app = create_app()
