"""Real local Postgres fixture with per-test transaction rollback (research.md #4, T019).

Tests run against TEST_DATABASE_URL, never DATABASE_URL — each test gets a
Session bound to a single connection/transaction that is rolled back afterward,
so tests stay isolated without needing to truncate tables between runs.
"""

from __future__ import annotations

import os
from collections.abc import Generator

import pytest
from sqlalchemy.orm import sessionmaker
from sqlmodel import Session, create_engine

import src.models  # noqa: F401  (registers tables on SQLModel.metadata)

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+psycopg2://padel:padel@localhost:5432/padel_match_management_test",
)

engine = create_engine(TEST_DATABASE_URL)


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    connection = engine.connect()
    transaction = connection.begin()
    session_factory = sessionmaker(bind=connection, class_=Session, expire_on_commit=False)
    session = session_factory()

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()
