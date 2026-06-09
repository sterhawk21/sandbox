"""Database engine + session helpers.

SQLite to start; because everything goes through SQLModel/SQLAlchemy, moving to Postgres for the
hosted future is a one-line ``HUB_DB_URL`` change.
"""

from __future__ import annotations

from collections.abc import Iterator

from sqlmodel import Session, SQLModel, create_engine

from hub.config import settings

_connect_args = {"check_same_thread": False} if settings.db_url.startswith("sqlite") else {}
engine = create_engine(settings.db_url, connect_args=_connect_args)


def init_db() -> None:
    # importing models registers them on SQLModel.metadata
    from hub.data import models  # noqa: F401

    SQLModel.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session
