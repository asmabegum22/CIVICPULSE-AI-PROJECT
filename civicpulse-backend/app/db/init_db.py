from app.db import models  # noqa: F401
from app.db.session import Base, engine


def init_database() -> None:
    """Create all CivicPulse AI tables if they do not exist."""
    Base.metadata.create_all(bind=engine)
