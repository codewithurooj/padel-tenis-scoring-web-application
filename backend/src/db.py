"""Database engine/session factory (research.md #3, #4).

DATABASE_URL is read from the environment at import time (see backend/.env.example);
callers that need a different database (e.g. the integration test suite) construct
their own engine against TEST_DATABASE_URL rather than importing `engine` from here.
"""

from __future__ import annotations

import os

from sqlmodel import Session, create_engine

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql+psycopg2://padel:padel@localhost:5432/padel_match_management",
)

engine = create_engine(DATABASE_URL)


def get_session() -> Session:
    return Session(engine)
