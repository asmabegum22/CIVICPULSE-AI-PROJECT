import logging
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

logger = logging.getLogger("civicpulse.db")


class Base(DeclarativeBase):
    pass


def _build_engine():
    settings = get_settings()
    url = settings.database_url
    try:
        connect_args = {"connect_timeout": 3} if url.startswith("postgresql") else {}
        eng = create_engine(url, pool_pre_ping=True, connect_args=connect_args)
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Connected to primary database: %s", url.split("@")[-1])
        return eng, "postgresql"
    except Exception as exc:
        if settings.allow_sqlite_fallback:
            logger.warning(
                "PostgreSQL unavailable (%s). Using explicit SQLite dev fallback: %s",
                exc.__class__.__name__,
                settings.sqlite_fallback_url,
            )
            eng = create_engine(
                settings.sqlite_fallback_url,
                connect_args={"check_same_thread": False},
            )
            return eng, "sqlite-dev-fallback"
        logger.error("PostgreSQL connection failed and ALLOW_SQLITE_FALLBACK is false: %s", exc)
        # Return configured engine so startup/health surfaces exact DB error cleanly
        eng = create_engine(url, pool_pre_ping=True)
        return eng, "postgresql-disconnected"


engine, DB_BACKEND_MODE = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
