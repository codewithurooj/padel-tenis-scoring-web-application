"""Integration test (T055): end_match transitions status to COMPLETED only when the
scoring-engine reports a win, and further point/undo calls then 409."""

from __future__ import annotations

import uuid

import pytest
from sqlmodel import Session

from src.services.match_service import create_match
from src.services.scoring_service import (
    MatchNotOngoingError,
    MatchNotWinnableError,
    award_point,
    end_match,
    undo,
)


def _new_match(db_session: Session, match_type: str = "BEST_OF_1"):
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


def test_end_match_rejected_before_win_condition(db_session: Session) -> None:
    match = _new_match(db_session)
    award_point(db_session, match.id, "A", uuid.uuid4())

    with pytest.raises(MatchNotWinnableError):
        end_match(db_session, match.id)


def test_end_match_completes_after_win_condition(db_session: Session) -> None:
    match = _new_match(db_session)
    for _ in range(6):
        for _ in range(4):
            award_point(db_session, match.id, "A", uuid.uuid4())

    result = end_match(db_session, match.id)

    assert result["status"] == "COMPLETED"


def test_point_and_undo_rejected_after_end(db_session: Session) -> None:
    match = _new_match(db_session)
    for _ in range(6):
        for _ in range(4):
            award_point(db_session, match.id, "A", uuid.uuid4())
    end_match(db_session, match.id)

    with pytest.raises(MatchNotOngoingError):
        award_point(db_session, match.id, "A", uuid.uuid4())

    with pytest.raises(MatchNotOngoingError):
        undo(db_session, match.id, uuid.uuid4())
