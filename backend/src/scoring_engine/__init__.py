"""Public interface: see contracts/scoring-engine-interface.md."""

from .engine import ScoringEngine
from .models import (
    MatchConfig,
    MatchStatus,
    MatchType,
    PointDisplay,
    ScoreEvent,
    ScoreState,
    Team,
)

__all__ = [
    "ScoringEngine",
    "MatchConfig",
    "MatchType",
    "Team",
    "MatchStatus",
    "ScoreState",
    "ScoreEvent",
    "PointDisplay",
]
