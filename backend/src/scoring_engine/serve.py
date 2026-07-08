"""derive_current_server: reconstructs whose turn it is to serve from an
event log (research.md #1/#2). Purely additive — engine.py/models.py are not
modified. No persistence, no framework dependency (Constitution Principle I).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .models import MatchStatus, ScoreEvent, ScoreState, Team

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
class ServerSlot:
    team: Team
    player_index: int  # 0 (singles, or doubles "Player 1") | 1 (doubles "Player 2" only)


def derive_current_server(events: list[ScoreEvent], is_doubles: bool) -> ServerSlot:
    """Determines the current server from `events` (research.md #1).

    Walks the log once to count cumulative games completed so far (a game
    completes whenever `games_a`, `games_b`, `sets_a`, or `sets_b` increases
    between consecutive states — this also counts a tie-break's concluding
    point as exactly one game, since it increments `sets_a`/`sets_b` without
    an intervening `games_a`/`games_b` increment). That count determines the
    base rotation slot (singles: mod 2; doubles: mod 4, A1->B1->A2->B2).

    During an active tie-break, the base slot is offset by how many
    tie-break points have already been played, per the 1-point-then-every-2
    alternation rule (research.md #2).
    """
    n = 2 if not is_doubles else 4

    games_completed = 0
    prev = _INITIAL_STATE
    current = _INITIAL_STATE
    for event in events:
        curr = event.resulting_state
        if (
            curr.games_a > prev.games_a
            or curr.games_b > prev.games_b
            or curr.sets_a > prev.sets_a
            or curr.sets_b > prev.sets_b
        ):
            games_completed += 1
        prev = curr
        current = curr

    base_slot = games_completed % n

    if current.is_tie_break:
        points_played = current.points_a + current.points_b
        offset = math.ceil(points_played / 2)
        slot = (base_slot + offset) % n
    else:
        slot = base_slot

    if slot < 2:
        return ServerSlot(team=Team.A if slot == 0 else Team.B, player_index=0)
    return ServerSlot(team=Team.A if slot == 2 else Team.B, player_index=1)
