"""FastAPI dependencies (T017)."""

from __future__ import annotations

from collections.abc import Generator

from sqlmodel import Session

from src.db import engine


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
