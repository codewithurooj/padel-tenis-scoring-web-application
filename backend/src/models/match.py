"""Match table (data-model.md Entity: Match)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel

from src.models.enums import MatchStatus
from src.scoring_engine.models import MatchType

__all__ = ["Match", "MatchType", "MatchStatus"]


class Match(SQLModel, table=True):
    __tablename__ = "match"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    match_name: Optional[str] = Field(default=None, max_length=100)
    team_a_name: str = Field(max_length=50)
    team_b_name: str = Field(max_length=50)
    match_type: MatchType
    tie_break_enabled: bool
    status: MatchStatus = Field(default=MatchStatus.ONGOING)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc), nullable=False
    )
