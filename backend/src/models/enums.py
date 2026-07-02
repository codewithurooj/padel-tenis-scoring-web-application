"""Persistence-layer enums shared across models (data-model.md).

`MatchType` is intentionally NOT redefined here — `Match.match_type` reuses
`src.scoring_engine.models.MatchType` directly since it is passed straight into
`MatchConfig` when rehydrating a `ScoringEngine` (scoring_service.py), so there is
nothing to translate at the boundary.
"""

from __future__ import annotations

from enum import Enum


class MatchStatus(str, Enum):
    """Match-management-only status (3 values) — distinct from the scoring-engine's
    2-value MatchStatus (ONGOING/COMPLETED). PAUSED has no meaning inside the engine
    itself; it only ever sees ONGOING matches (data-model.md State Transitions)."""

    ONGOING = "ONGOING"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"


class TeamSide(str, Enum):
    """Which side of the match. Converted to/from scoring_engine.models.Team at the
    service-layer boundary (scoring_service.py) — see data-model.md Entity: Team."""

    A = "A"
    B = "B"


class ActionType(str, Enum):
    """v1 only ever logs POINT events (data-model.md Entity: ScoreEvent)."""

    POINT = "POINT"
