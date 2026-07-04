"""Integration test (T035): awarding points in tie-break mode returns numeric point
display (not Love/15/30/40)."""

from __future__ import annotations

import uuid

from sqlmodel import Session

from src.services.match_service import create_match
from src.services.scoring_service import award_point


def _award(db_session: Session, match_id, team: str) -> dict:
    return award_point(db_session, match_id, team, uuid.uuid4())


def test_tie_break_numeric_point_display(db_session: Session) -> None:
    match = create_match(
        db_session,
        match_name=None,
        team_a_name="Team A",
        team_b_name="Team B",
        team_a_players=["Alice", "Ana"],
        team_b_players=["Bea", "Bella"],
        match_type="BEST_OF_3",
        tie_break_enabled=True,
    )

    # Drive games to 6-6 without ending the set: alternate winning games 6 times each,
    # holding serve every 4 points (A wins games with A points, B wins with B points).
    for _ in range(6):
        for _ in range(4):
            result = _award(db_session, match.id, "A")
        for _ in range(4):
            result = _award(db_session, match.id, "B")

    assert result["score"]["games_a"] == 6
    assert result["score"]["games_b"] == 6
    assert result["score"]["is_tie_break"] is True

    result = _award(db_session, match.id, "A")
    assert result["score"]["points_a_display"] == "1"
    assert result["score"]["points_b_display"] == "0"
