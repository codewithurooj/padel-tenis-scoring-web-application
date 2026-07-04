"""Integration test (T046): a retried undo with the same client_request_id does not
double-undo (ADR-0002)."""

from __future__ import annotations

import uuid

from sqlmodel import Session

from src.services.match_service import create_match
from src.services.scoring_service import award_point, undo


def test_retried_undo_does_not_double_undo(db_session: Session) -> None:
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
    award_point(db_session, match.id, "A", uuid.uuid4())
    award_point(db_session, match.id, "A", uuid.uuid4())  # now at "30"

    undo_request_id = uuid.uuid4()
    first = undo(db_session, match.id, undo_request_id)
    assert first["score"]["points_a_display"] == "15"

    second = undo(db_session, match.id, undo_request_id)
    assert second["score"]["points_a_display"] == "15"
