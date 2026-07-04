"""Integration test (T044): undo reverts to the exact prior state, including across
game/set/tie-break boundaries."""

from __future__ import annotations

import uuid

from sqlmodel import Session

from src.services.match_service import create_match
from src.services.scoring_service import award_point, undo


def _new_match(db_session: Session, tie_break_enabled: bool = True):
    return create_match(
        db_session,
        match_name=None,
        team_a_name="Team A",
        team_b_name="Team B",
        team_a_players=["Alice", "Ana"],
        team_b_players=["Bea", "Bella"],
        match_type="BEST_OF_3",
        tie_break_enabled=tie_break_enabled,
    )


def _award(db_session: Session, match_id, team: str) -> dict:
    return award_point(db_session, match_id, team, uuid.uuid4())


def _undo(db_session: Session, match_id) -> dict:
    return undo(db_session, match_id, uuid.uuid4())


def test_undo_reverts_single_point(db_session: Session) -> None:
    match = _new_match(db_session)
    _award(db_session, match.id, "A")

    result = _undo(db_session, match.id)

    assert result["score"]["points_a_display"] == "Love"
    assert result["score"]["points_b_display"] == "Love"
    assert result["score"]["games_a"] == 0
    assert result["score"]["games_b"] == 0
    assert result["score"]["sets_a"] == 0
    assert result["score"]["sets_b"] == 0

    # A second undo, once the log is already empty, must stay a no-op — not
    # resurrect a phantom game/point (regression: reported Games showing 1
    # after a single point-then-undo sequence).
    second = _undo(db_session, match.id)
    assert second["score"]["points_a_display"] == "Love"
    assert second["score"]["games_a"] == 0
    assert second["score"]["games_b"] == 0


def test_undo_reverts_across_game_boundary(db_session: Session) -> None:
    match = _new_match(db_session)
    for _ in range(4):
        _award(db_session, match.id, "A")  # wins the game, games_a=1, points reset

    result = _undo(db_session, match.id)

    assert result["score"]["games_a"] == 0
    assert result["score"]["points_a_display"] == "40"


def test_undo_reverts_across_set_boundary(db_session: Session) -> None:
    match = _new_match(db_session, tie_break_enabled=False)
    # Win 6 games straight for A to close the set (2-game margin at 6-0).
    for _ in range(6):
        for _ in range(4):
            _award(db_session, match.id, "A")

    result = _undo(db_session, match.id)

    assert result["score"]["sets_a"] == 0
    assert result["score"]["games_a"] == 5


def test_undo_reverts_across_tie_break_boundary(db_session: Session) -> None:
    match = _new_match(db_session, tie_break_enabled=True)
    for _ in range(6):
        for _ in range(4):
            _award(db_session, match.id, "A")
        for _ in range(4):
            _award(db_session, match.id, "B")
    # Now at 6-6, entering tie-break; award one tie-break point then undo it.
    _award(db_session, match.id, "A")

    result = _undo(db_session, match.id)

    assert result["score"]["is_tie_break"] is True
    assert result["score"]["points_a_display"] == "0"
    assert result["score"]["games_a"] == 6
    assert result["score"]["games_b"] == 6
