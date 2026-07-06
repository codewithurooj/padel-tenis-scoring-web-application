"""derive_set_scores: reconstructs each completed set's final game score from
an event log (research.md #4). Purely additive — engine.py/models.py are not
modified. No persistence, no framework dependency (Constitution Principle I).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .models import MatchStatus, ScoreEvent, ScoreState

_INITIAL_STATE = ScoreState(
    points_a=0,
    points_b=0,
    games_a=0,
    games_b=0,
    sets_a=0,
    sets_b=0,
    is_tie_break=False,
    status=MatchStatus.ONGOING,
    winner=None,
)


@dataclass(frozen=True)
class SetScore:
    games_a: int
    games_b: int
    tie_break_loser_points: Optional[int] = None


def derive_set_scores(events: list[ScoreEvent]) -> list[SetScore]:
    """Walks `events` in order, emitting one SetScore per completed set.

    Each event's `resulting_state` already reflects games/sets *after* that
    point (with games reset to 0-0 in the same transition that increments
    sets), so a just-finished set's game score is reconstructed from the
    *previous* state's games plus the triggering team's +1 — or, if the
    previous state was mid-tie-break, the 7-6(N) display convention.
    """
    set_scores: list[SetScore] = []
    prev: ScoreState = _INITIAL_STATE

    for event in events:
        curr = event.resulting_state

        if curr.sets_a > prev.sets_a:
            if prev.is_tie_break:
                set_scores.append(
                    SetScore(games_a=7, games_b=6, tie_break_loser_points=prev.points_b)
                )
            else:
                set_scores.append(
                    SetScore(games_a=prev.games_a + 1, games_b=prev.games_b, tie_break_loser_points=None)
                )
        elif curr.sets_b > prev.sets_b:
            if prev.is_tie_break:
                set_scores.append(
                    SetScore(games_a=6, games_b=7, tie_break_loser_points=prev.points_a)
                )
            else:
                set_scores.append(
                    SetScore(games_a=prev.games_a, games_b=prev.games_b + 1, tie_break_loser_points=None)
                )

        prev = curr

    return set_scores
