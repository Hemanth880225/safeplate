"""Database connection: Postgres if DATABASE_URL is set, otherwise a local SQLite file."""

import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


class Base(DeclarativeBase):
    pass


def make_engine(url: str) -> Engine:
    # Neon gives a "postgresql://" address; SQLAlchemy also needs the driver name.
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)

    # pool_pre_ping reconnects if a sleeping database dropped the connection.
    engine = create_engine(url, pool_pre_ping=True)

    if engine.dialect.name == "sqlite":
        # SQLite ignores foreign keys unless we switch them on.
        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, _record):
            connection.execute("PRAGMA foreign_keys=ON")

    return engine


DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{(ROOT / 'safeplate.db').as_posix()}"
engine = make_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
