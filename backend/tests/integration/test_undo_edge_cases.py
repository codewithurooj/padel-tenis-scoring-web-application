"""Integration test (T045): undo is a no-op when the event log is empty, and 409 when
the match is not ONGOING."""

from __future__ import annotations

import uuid

import pytest
from sqlmodel import Session

from src.models import MatchStatus
from src.services.match_service import create_match
from src.services.scoring_service import MatchNotOngoingError, undo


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


def test_undo_is_noop_when_no_events(db_session: Session) -> None:
    match = _new_match(db_session)

    result = undo(db_session, match.id, uuid.uuid4())

    assert result["score"]["points_a_display"] == "Love"
    assert result["score"]["points_b_display"] == "Love"


@pytest.mark.parametrize("status", [MatchStatus.PAUSED, MatchStatus.COMPLETED])
def test_undo_rejected_when_not_ongoing(db_session: Session, status: MatchStatus) -> None:
    match = _new_match(db_session)
    match.status = status
    db_session.add(match)
    db_session.commit()

    with pytest.raises(MatchNotOngoingError):
        undo(db_session, match.id, uuid.uuid4())
