"""SQLModel table models for 002-match-management (data-model.md).

Importing this package registers every table on SQLModel.metadata, which is what
alembic/env.py and tests/integration/conftest.py rely on for migrations/schema setup.
"""

from __future__ import annotations

from src.models.enums import ActionType, MatchStatus, TeamSide
from src.models.match import Match, MatchType
from src.models.player import Player
from src.models.score import Score
from src.models.score_event import AppliedUndoRequest, ScoreEvent
from src.models.team import Team

__all__ = [
    "ActionType",
    "AppliedUndoRequest",
    "Match",
    "MatchStatus",
    "MatchType",
    "Player",
    "Score",
    "ScoreEvent",
    "Team",
    "TeamSide",
]
