"""Integration tests for the serve indicator (004 US1 T012, US2 T014):
drives real matches through the create_match/award_point/undo service layer
(never hand-crafts DB rows) and asserts the derived `score.server` field on
the resulting MatchDetail dict."""

from __future__ import annotations

import uuid

from sqlmodel import Session

from src.services.match_service import create_match, get_match
from src.services.scoring_service import award_point, undo


def _new_doubles_match(db_session: Session, tie_break_enabled: bool = True):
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


def _win_game(db_session: Session, match_id, winner: str) -> dict:
    result: dict = {}
    for _ in range(4):
        result = _award(db_session, match_id, winner)
    return result


def test_doubles_server_rotates_a1_b1_a2_b2(db_session: Session) -> None:
    match = _new_doubles_match(db_session)

    result = _win_game(db_session, match.id, "A")  # game 1 done -> game 2 serves B1
    assert result["score"]["server"] == {"team": "B", "player_name": "Bea"}

    result = _win_game(db_session, match.id, "B")  # game 2 done -> game 3 serves A2
    assert result["score"]["server"] == {"team": "A", "player_name": "Ana"}

    result = _win_game(db_session, match.id, "A")  # game 3 done -> game 4 serves B2
    assert result["score"]["server"] == {"team": "B", "player_name": "Bella"}

    result = _win_game(db_session, match.id, "B")  # game 4 done -> game 5 serves A1 (cycle repeats)
    assert result["score"]["server"] == {"team": "A", "player_name": "Alice"}


def test_doubles_server_continues_across_set_boundary(db_session: Session) -> None:
    match = _new_doubles_match(db_session)

    # Set 1: Team A wins 6-4 (10 games total).
    for winner in ["B", "B", "B", "B", "A", "A", "A", "A", "A", "A"]:
        result = _win_game(db_session, match.id, winner)

    assert result["score"]["sets_a"] == 1
    # 10 games completed -> slot = 10 % 4 = 2 -> Team A's player 2 (Ana) serves game 11.
    assert result["score"]["server"] == {"team": "A", "player_name": "Ana"}


def test_organizer_and_spectator_polls_see_identical_server(db_session: Session) -> None:
    """Simulates an organizer's view and a spectator's poll both fetching the
    same match via GET — both must see byte-identical `server` (FR-006)."""
    match = _new_doubles_match(db_session)
    _win_game(db_session, match.id, "A")

    organizer_view = get_match(db_session, match.id)
    spectator_view = get_match(db_session, match.id)

    assert organizer_view["score"]["server"] == spectator_view["score"]["server"]
    assert organizer_view["score"]["server"] == {"team": "B", "player_name": "Bea"}


def test_undo_across_set_boundary_reverts_server_via_api(db_session: Session) -> None:
    match = _new_doubles_match(db_session)
    for winner in ["B", "B", "B", "B", "A", "A", "A", "A", "A"]:
        _win_game(db_session, match.id, winner)
    # 9 games completed, one point into game 10.
    result = _award(db_session, match.id, "A")
    result = _award(db_session, match.id, "A")
    result = _award(db_session, match.id, "A")
    result = _award(db_session, match.id, "A")  # wins game 10 and the set (10 games)
    assert result["score"]["sets_a"] == 1
    assert result["score"]["server"] == {"team": "A", "player_name": "Ana"}

    result = undo(db_session, match.id, uuid.uuid4())  # undo the set-winning point
    assert result["score"]["sets_a"] == 0
    # Back to 9 games completed -> slot = 9 % 4 = 1 -> Team B's player 1 (Bea).
    assert result["score"]["server"] == {"team": "B", "player_name": "Bea"}
