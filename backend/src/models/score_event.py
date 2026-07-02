"""ScoreEvent + AppliedUndoRequest tables (data-model.md Entity: ScoreEvent; ADR-0002).

ScoreEvent is the append-only, ordered source of truth for undo and history. Each row
snapshots the ScoreState immediately after that point was applied, so undo restores
prior state by reading the new-last row rather than replaying from event 0 (see
scoring_service.py "Rehydration").

AppliedUndoRequest exists solely so a retried "undo" request (same client_request_id)
is a no-op rather than double-undoing — undo *removes* a ScoreEvent row, so the
row-level unique-constraint trick used for point-award idempotency doesn't apply to it
(ADR-0002).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import Field, SQLModel, UniqueConstraint

from src.models.enums import ActionType, TeamSide

__all__ = ["ScoreEvent", "AppliedUndoRequest"]


class ScoreEvent(SQLModel, table=True):
    __tablename__ = "score_event"
    __table_args__ = (
        UniqueConstraint(
            "match_id", "client_request_id", name="uq_score_event_match_client_request"
        ),
    )

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    match_id: uuid.UUID = Field(
        foreign_key="match.id", nullable=False, ondelete="CASCADE"
    )
    sequence: int
    team: TeamSide
    action_type: ActionType = Field(default=ActionType.POINT)
    client_request_id: uuid.UUID

    resulting_points_a: int
    resulting_points_b: int
    resulting_games_a: int
    resulting_games_b: int
    resulting_sets_a: int
    resulting_sets_b: int
    resulting_is_tie_break: bool

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc), nullable=False
    )


class AppliedUndoRequest(SQLModel, table=True):
    """Idempotency marker for the undo action (research.md #2, ADR-0002)."""

    __tablename__ = "applied_undo_request"

    match_id: uuid.UUID = Field(
        foreign_key="match.id", primary_key=True, ondelete="CASCADE"
    )
    client_request_id: uuid.UUID = Field(primary_key=True)
    resulting_sequence: Optional[int] = Field(default=None)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc), nullable=False
    )
