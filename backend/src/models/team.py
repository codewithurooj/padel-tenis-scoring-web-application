"""Team table (data-model.md Entity: Team).

Exactly 2 rows per Match (sides A/B), created atomically with the Match and never
added/removed afterward (see match_service.create_match).
"""

from __future__ import annotations

import uuid

from sqlmodel import Field, SQLModel

from src.models.enums import TeamSide

__all__ = ["Team", "TeamSide"]


class Team(SQLModel, table=True):
    __tablename__ = "team"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    match_id: uuid.UUID = Field(
        foreign_key="match.id", nullable=False, ondelete="CASCADE"
    )
    team_name: str = Field(max_length=50)
    side: TeamSide
