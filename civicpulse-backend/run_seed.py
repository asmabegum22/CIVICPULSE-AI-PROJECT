import argparse

from app.db.init_db import init_database
from app.db.seed import seed_demo_data
from app.db.session import DB_BACKEND_MODE, SessionLocal


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize and seed CivicPulse AI database.")
    parser.add_argument("--reset", action="store_true", help="Clear existing data before seeding.")
    args = parser.parse_args()

    init_database()
    db = SessionLocal()
    try:
        counts = seed_demo_data(db, reset=args.reset)
        print(f"CivicPulse AI seed complete ({DB_BACKEND_MODE}): {counts}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
