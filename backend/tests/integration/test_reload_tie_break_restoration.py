"""Integration test (T051): GET /matches/{matchId} mid-tie-break restores is_tie_break
and numeric point display correctly (not Love/15/30/40)."""

from __future__ import annotations

import uuid

from sqlmodel import Session

from src.services.match_service import create_match, get_match
from src.services.scoring_service import award_point


def test_get_match_restores_tie_break_state(db_session: Session) -> None:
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

    for _ in range(6):
        for _ in range(4):
            award_point(db_session, match.id, "A", uuid.uuid4())
        for _ in range(4):
            award_point(db_session, match.id, "B", uuid.uuid4())
    award_point(db_session, match.id, "A", uuid.uuid4())  # first tie-break point

    reloaded = get_match(db_session, match.id)

    assert reloaded["score"]["is_tie_break"] is True
    assert reloaded["score"]["points_a_display"] == "1"
    assert reloaded["score"]["points_b_display"] == "0"
    assert reloaded["score"]["games_a"] == 6
    assert reloaded["score"]["games_b"] == 6
