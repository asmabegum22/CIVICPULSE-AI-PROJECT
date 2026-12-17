from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import DB_BACKEND_MODE, get_db

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict:
    settings = get_settings()
    db_ok = False
    db_error = None
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception as exc:
        db_error = str(exc)

    return {
        "status": "healthy" if db_ok else "degraded",
        "service": settings.app_name,
        "environment": settings.app_env,
        "database_mode": DB_BACKEND_MODE,
        "database_connected": db_ok,
        "database_error": db_error,
    }
