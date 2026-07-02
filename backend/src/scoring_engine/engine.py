"""ScoringEngine: pure, in-memory state machine driven by an event log.

See specs/001-scoring-engine/contracts/scoring-engine-interface.md for the public contract.
"""

from __future__ import annotations

from dataclasses import replace

from .models import MatchConfig, MatchStatus, ScoreEvent, ScoreState, Team


class ScoringEngine:
    """Owns one match's event log and derives its current ScoreState (FR-016)."""

    def __init__(self, config: MatchConfig) -> None:
        self._config = config
        self._events: list[ScoreEvent] = []
        self._initial_state = ScoreState(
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
        self._state = self._initial_state

    @property
    def state(self) -> ScoreState:
        return self._state

    @property
    def events(self) -> tuple[ScoreEvent, ...]:
        return tuple(self._events)

    def award_point(self, team: Team) -> ScoreState:
        current = self._state
        if current.status == MatchStatus.COMPLETED:
            return current

        if current.is_tie_break:
            new_state = self._award_tie_break_point(current, team)
        else:
            new_state = self._award_normal_point(current, team)
        new_state = self._apply_match_completion(new_state)

        self._events.append(
            ScoreEvent(sequence=len(self._events), team=team, resulting_state=new_state)
        )
        self._state = new_state
        return new_state

    def undo(self) -> ScoreState:
        if not self._events:
            return self._state

        self._events.pop()
        self._state = self._events[-1].resulting_state if self._events else self._initial_state
        return self._state

    def _apply_match_completion(self, state: ScoreState) -> ScoreState:
        sets_to_win = self._config.sets_to_win
        if state.sets_a >= sets_to_win:
            return replace(state, status=MatchStatus.COMPLETED, winner=Team.A)
        if state.sets_b >= sets_to_win:
            return replace(state, status=MatchStatus.COMPLETED, winner=Team.B)
        return state

    def _award_normal_point(self, current: ScoreState, team: Team) -> ScoreState:
        points_a = current.points_a + (1 if team is Team.A else 0)
        points_b = current.points_b + (1 if team is Team.B else 0)
        games_a = current.games_a
        games_b = current.games_b
        sets_a = current.sets_a
        sets_b = current.sets_b
        is_tie_break = current.is_tie_break

        if points_a >= 4 and points_a - points_b >= 2:
            games_a += 1
            points_a = 0
            points_b = 0
        elif points_b >= 4 and points_b - points_a >= 2:
            games_b += 1
            points_a = 0
            points_b = 0

        if games_a >= 6 and games_a - games_b >= 2:
            sets_a += 1
            games_a, games_b, is_tie_break = 0, 0, False
        elif games_b >= 6 and games_b - games_a >= 2:
            sets_b += 1
            games_a, games_b, is_tie_break = 0, 0, False
        elif games_a == 6 and games_b == 6:
            is_tie_break = self._config.tie_break_enabled

        return replace(
            current,
            points_a=points_a,
            points_b=points_b,
            games_a=games_a,
            games_b=games_b,
            sets_a=sets_a,
            sets_b=sets_b,
            is_tie_break=is_tie_break,
        )

    def _award_tie_break_point(self, current: ScoreState, team: Team) -> ScoreState:
        points_a = current.points_a + (1 if team is Team.A else 0)
        points_b = current.points_b + (1 if team is Team.B else 0)
        games_a = current.games_a
        games_b = current.games_b
        sets_a = current.sets_a
        sets_b = current.sets_b
        is_tie_break = True

        if points_a >= 7 and points_a - points_b >= 2:
            sets_a += 1
            games_a, games_b, points_a, points_b, is_tie_break = 0, 0, 0, 0, False
        elif points_b >= 7 and points_b - points_a >= 2:
            sets_b += 1
            games_a, games_b, points_a, points_b, is_tie_break = 0, 0, 0, 0, False

        return replace(
            current,
            points_a=points_a,
            points_b=points_b,
            games_a=games_a,
            games_b=games_b,
            sets_a=sets_a,
            sets_b=sets_b,
            is_tie_break=is_tie_break,
        )
