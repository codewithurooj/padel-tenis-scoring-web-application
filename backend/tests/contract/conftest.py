"""TestClient fixture for contract tests, DB-backed against TEST_DATABASE_URL.

Each test runs inside a rolled-back transaction, same isolation strategy as
tests/integration/conftest.py (research.md #4), but scoped separately since
pytest conftest fixtures aren't visible across sibling directories.
"""

from __future__ import annotations

import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from sqlmodel import Session, create_engine

import src.models  # noqa: F401  (registers tables on SQLModel.metadata)
from src.api.deps import get_session
from src.api.main import app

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


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def _get_session_override() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_session] = _get_session_override
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_session, None)
