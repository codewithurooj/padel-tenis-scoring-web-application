"""In-memory data model for the scoring engine (points -> games -> sets -> match).

No persistence or serialization here; see specs/001-scoring-engine/data-model.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional, Union


class Team(Enum):
    A = "A"
    B = "B"


class MatchType(Enum):
    BEST_OF_1 = "BEST_OF_1"
    BEST_OF_3 = "BEST_OF_3"


class MatchStatus(Enum):
    ONGOING = "ONGOING"
    COMPLETED = "COMPLETED"


class PointDisplay(Enum):
    LOVE = "Love"
    FIFTEEN = "15"
    THIRTY = "30"
    FORTY = "40"


_NORMAL_POINT_DISPLAY = {
    0: PointDisplay.LOVE,
    1: PointDisplay.FIFTEEN,
    2: PointDisplay.THIRTY,
}


@dataclass(frozen=True)
class MatchConfig:
    """Immutable configuration fixed for the lifetime of a match (FR-017)."""

    match_type: MatchType
    tie_break_enabled: bool

    @property
    def sets_to_win(self) -> int:
        return 1 if self.match_type is MatchType.BEST_OF_1 else 2


@dataclass(frozen=True)
class ScoreState:
    """Fully-derived scoring state, always reconstructable from the event log."""

    points_a: int
    points_b: int
    games_a: int
    games_b: int
    sets_a: int
    sets_b: int
    is_tie_break: bool
    status: MatchStatus
    winner: Optional[Team] = None

    def display_points(self, team: Team) -> Union[PointDisplay, str, int]:
        """Derived point display for `team` (FR-002, FR-007).

        Tie-break mode: raw numeric point count. Normal mode: Love/15/30/40,
        or "Deuce" / "Advantage A" / "Advantage B" once both teams reach 40.
        """
        if self.is_tie_break:
            return self.points_a if team is Team.A else self.points_b

        a, b = self.points_a, self.points_b
        if a >= 3 and b >= 3:
            if a == b:
                return "Deuce"
            leader = Team.A if a > b else Team.B
            return f"Advantage {leader.value}"

        own = a if team is Team.A else b
        return _NORMAL_POINT_DISPLAY.get(own, PointDisplay.FORTY)


@dataclass(frozen=True)
class ScoreEvent:
    """One immutable point-award action plus the resulting state snapshot (FR-012)."""

    sequence: int
    team: Team
    resulting_state: ScoreState
