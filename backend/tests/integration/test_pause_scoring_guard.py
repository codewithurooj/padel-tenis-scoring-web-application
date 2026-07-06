"""Integration test (T067): point/undo requests against a PAUSED match are
rejected with 409 (FR-006, FR-011)."""

from __future__ import annotations

import uuid

import pytest
from sqlmodel import Session

from src.services.match_service import create_match
from src.services.scoring_service import MatchNotOngoingError, award_point, pause_match, undo


def _new_match(db_session: Session, match_type: str = "BEST_OF_3"):
    return create_match(
        db_session,
        match_name=None,
        team_a_name="Team A",
        team_b_name="Team B",
        team_a_players=["Alice", "Ana"],
        team_b_players=["Bea", "Bella"],
        match_type=match_type,
        tie_break_enabled=True,
    )


def test_award_point_rejected_when_paused(db_session: Session) -> None:
    match = _new_match(db_session)
    pause_match(db_session, match.id)

    with pytest.raises(MatchNotOngoingError):
        award_point(db_session, match.id, "A", uuid.uuid4())


def test_undo_rejected_when_paused(db_session: Session) -> None:
    match = _new_match(db_session)
    award_point(db_session, match.id, "A", uuid.uuid4())
    pause_match(db_session, match.id)

    with pytest.raises(MatchNotOngoingError):
        undo(db_session, match.id, uuid.uuid4())
