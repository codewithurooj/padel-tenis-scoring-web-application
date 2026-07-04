"""Integration test (T050): GET /matches/{matchId} after several point-award/undo
calls returns state identical to what was last persisted (FR-007)."""

from __future__ import annotations

import uuid

from sqlmodel import Session

from src.services.match_service import create_match, get_match
from src.services.scoring_service import award_point, undo


def _new_match(db_session: Session):
    return create_match(
        db_session,
        match_name=None,
        team_a_name="Team A",
        team_b_name="Team B",
        team_a_players=["Alice", "Ana"],
        team_b_players=["Bea", "Bella"],
        match_type="BEST_OF_3",
        tie_break_enabled=True,
    )


def test_get_match_reflects_last_persisted_state_after_mixed_actions(
    db_session: Session,
) -> None:
    match = _new_match(db_session)

    award_point(db_session, match.id, "A", uuid.uuid4())
    award_point(db_session, match.id, "A", uuid.uuid4())
    award_point(db_session, match.id, "B", uuid.uuid4())
    last_result = undo(db_session, match.id, uuid.uuid4())

    reloaded = get_match(db_session, match.id)

    assert reloaded["score"] == last_result["score"]
    assert reloaded["status"] == last_result["status"]
