"""Integration test (T036): point award is rejected with 409 against a match whose
status is not ONGOING (FR-006)."""

from __future__ import annotations

import uuid

import pytest
from sqlmodel import Session

from src.models import MatchStatus
from src.services.match_service import create_match
from src.services.scoring_service import MatchNotOngoingError, award_point


@pytest.mark.parametrize("status", [MatchStatus.PAUSED, MatchStatus.COMPLETED])
def test_award_point_rejected_when_not_ongoing(db_session: Session, status: MatchStatus) -> None:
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
    match.status = status
    db_session.add(match)
    db_session.commit()

    with pytest.raises(MatchNotOngoingError):
        award_point(db_session, match.id, "A", uuid.uuid4())
