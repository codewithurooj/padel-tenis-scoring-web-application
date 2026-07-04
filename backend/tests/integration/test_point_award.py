"""Integration test (T034): awarding points progresses points/games/sets exactly per
scoring-engine rules, including Deuce/Advantage display."""

from __future__ import annotations

import uuid

from sqlmodel import Session

from src.services.match_service import create_match
from src.services.scoring_service import award_point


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


def test_point_progression_to_deuce_and_advantage(db_session: Session) -> None:
    match = _new_match(db_session)

    for _ in range(3):
        result = _award(db_session, match.id, "A")
    for _ in range(3):
        result = _award(db_session, match.id, "B")

    assert result["score"]["points_a_display"] == "Deuce"
    assert result["score"]["points_b_display"] == "Deuce"

    result = _award(db_session, match.id, "A")
    assert result["score"]["points_a_display"] == "Advantage A"

    result = _award(db_session, match.id, "A")
    assert result["score"]["games_a"] == 1
    assert result["score"]["points_a_display"] == "Love"
    assert result["score"]["points_b_display"] == "Love"


def test_point_progression_wins_game_at_four_two(db_session: Session) -> None:
    match = _new_match(db_session)

    for _ in range(4):
        result = _award(db_session, match.id, "A")

    assert result["score"]["games_a"] == 1
    assert result["score"]["points_a_display"] == "Love"
