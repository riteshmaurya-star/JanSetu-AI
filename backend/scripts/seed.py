from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app.models  # noqa: F401
from app.core.bootstrap import seed_database
from app.core.database import Base, SessionLocal, engine


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db, verbose=True)
        print("Database seed completed successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
