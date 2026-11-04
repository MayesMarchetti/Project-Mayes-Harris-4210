"""Database connection for the data pipeline (not used by the web app).

Reads the same DATABASE_URL as the app, and uses the same driver
(mysql-connector-python) through SQLAlchemy. The pipeline runs on your own
computer, so point DATABASE_URL in .env at a MySQL server your computer can
reach, e.g. a local one:

    DATABASE_URL=mysql://root:password@127.0.0.1:3306/georgia_outdoors
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parent.parent


def get_engine(pool_size=5, max_overflow=10):
    load_dotenv(ROOT / ".env")
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError(
            "DATABASE_URL is not set. Put a MySQL connection string in .env, e.g. "
            "DATABASE_URL=mysql://root:password@127.0.0.1:3306/georgia_outdoors"
        )
    # make_url also decodes a percent-encoded password (%40 -> @).
    return create_engine(
        make_url(url).set(drivername="mysql+mysqlconnector"),
        pool_size=pool_size,
        max_overflow=max_overflow,
        pool_pre_ping=True,
        pool_recycle=3600,
    )
