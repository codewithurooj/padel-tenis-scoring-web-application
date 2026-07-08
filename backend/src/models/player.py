"""Player table (data-model.md Entity: Player).

Exactly 2 rows per Team (4 per Match), enforced at the service layer during match
creation (FR-003, FR-004) rather than a DB-level CHECK — see data-model.md rationale.
"""

from __future__ import annotations

import uuid

from sqlmodel import Field, SQLModel

__all__ = ["Player"]


class Player(SQLModel, table=True):
    __tablename__ = "player"

    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    team_id: uuid.UUID = Field(
        foreign_key="team.id", nullable=False, ondelete="CASCADE"
    )
    player_name: str = Field(max_length=50)
    slot: int = Field(
        description=(
            "0 or 1. Fixes which of a team's players is 'Player 1' vs 'Player 2' "
            "for serve-rotation purposes (specs/004-serve-indicator). Assigned once "
            "from submission order at match creation; never edited afterward."
        )
    )
