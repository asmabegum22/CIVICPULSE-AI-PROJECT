import logging
import os
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


class Settings:
    def __init__(self) -> None:
        self.app_name: str = os.getenv("APP_NAME", "CivicPulse AI API")
        self.app_env: str = os.getenv("APP_ENV", "development")
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO")

        self.database_url: str = os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg2://civicpulse_user:change_this_password@localhost:5432/civicpulse_db",
        )
        self.allow_sqlite_fallback: bool = (
            os.getenv("ALLOW_SQLITE_FALLBACK", "false").lower() == "true"
        )
        self.sqlite_fallback_url: str = os.getenv(
            "SQLITE_FALLBACK_URL", f"sqlite:///{(BASE_DIR / 'civicpulse_dev.db').as_posix()}"
        )

        self.jwt_secret_key: str = os.getenv(
            "JWT_SECRET_KEY", "dev-only-insecure-secret-change-in-env"
        )
        self.jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
        self.jwt_expire_minutes: int = int(os.getenv("JWT_EXPIRE_MINUTES", "720"))

        raw_origins = os.getenv(
            "CORS_ORIGINS", "http://localhost:4200,http://127.0.0.1:4200"
        )
        self.cors_origins: list[str] = [
            origin.strip() for origin in raw_origins.split(",") if origin.strip()
        ]

        self.demo_user_password: str = os.getenv(
            "DEMO_USER_PASSWORD", "CivicPulse@2026"
        )
        self.upload_dir: Path = BASE_DIR / "uploads"
        self.upload_dir.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    return Settings()


def setup_logging() -> logging.Logger:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    )
    return logging.getLogger("civicpulse")
