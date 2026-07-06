"""Integration test (003 US2 T009): GET /matches/{id} returns exactly 1 player
name per team for a singles match (never a blank/placeholder second slot), and
2 for a doubles match created in the same run. (GET /matches, the list route,
returns the existing MatchSummary shape and never included player names for
either cardinality — true since 002-match-management, not a 003 concern; see
contract tests for that route's shape.)"""

from __future__ import annotations

from sqlmodel import Session

from src.services.match_service import create_match, get_match


def test_get_match_detail_returns_exact_player_counts(db_session: Session) -> None:
    singles_match = create_match(
        db_session,
        match_name="Singles Showdown",
        team_a_name="Team A",
        team_b_name="Team B",
        team_a_players=["Alice"],
        team_b_players=["Bea"],
        match_type="BEST_OF_1",
        tie_break_enabled=True,
    )
    doubles_match = create_match(
        db_session,
        match_name="Doubles Derby",
        team_a_name="Team A",
        team_b_name="Team B",
        team_a_players=["Alice", "Ana"],
        team_b_players=["Bea", "Bella"],
        match_type="BEST_OF_1",
        tie_break_enabled=True,
    )

    singles_detail = get_match(db_session, singles_match.id)
    assert singles_detail["team_a_players"] == ["Alice"]
    assert singles_detail["team_b_players"] == ["Bea"]

    doubles_detail = get_match(db_session, doubles_match.id)
    assert doubles_detail["team_a_players"] == ["Alice", "Ana"]
    assert doubles_detail["team_b_players"] == ["Bea", "Bella"]
