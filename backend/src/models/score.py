"""Score table (data-model.md Entity: Score).

Denormalized mirror of the scoring-engine's ScoreState, kept for fast reads without
replaying ScoreEvent history on every page load. Never written to directly by an
endpoint handler — always overwritten wholesale from a ScoreState produced by
ScoringEngine.award_point/undo (see scoring_service.py "Rehydration").
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel

from src.models.enums import TeamSide

__all__ = ["Score"]


class Score(SQLModel, table=True):
    __tablename__ = "score"

    match_id: uuid.UUID = Field(
        foreign_key="match.id", primary_key=True, ondelete="CASCADE"
    )
    points_a: int = Field(default=0)
    points_b: int = Field(default=0)
    games_a: int = Field(default=0)
    games_b: int = Field(default=0)
    sets_a: int = Field(default=0)
    sets_b: int = Field(default=0)
    is_tie_break: bool = Field(default=False)
    winner: Optional[TeamSide] = Field(default=None)
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc), nullable=False
    )
