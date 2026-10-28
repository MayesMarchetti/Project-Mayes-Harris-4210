"""Shared MySQL connection setup. Credentials come from .env in the project root."""
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parent.parent
REQUIRED_VARS = ("DB_HOST", "DB_USER", "DB_NAME")


def get_engine(pool_size=5, max_overflow=10):
    """Create a pooled SQLAlchemy engine from the DB_* variables in .env."""
    load_dotenv(ROOT / ".env")
    missing = [name for name in REQUIRED_VARS if not os.getenv(name)]
    if missing:
        raise RuntimeError(
            f"Missing {', '.join(missing)}. Copy .env.example to .env and fill in your MySQL settings."
        )
    url = URL.create(
        "mysql+pymysql",
        username=os.environ["DB_USER"],
        password=os.getenv("DB_PASSWORD") or None,
        host=os.environ["DB_HOST"],
        port=int(os.getenv("DB_PORT") or 3306),
        database=os.environ["DB_NAME"],
        query={"charset": "utf8mb4"},
    )
    return create_engine(
        url,
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_pre_ping=True,   # transparently replace connections MySQL has closed
        pool_recycle=3600,
    )
