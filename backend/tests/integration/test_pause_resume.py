"""Integration test (T066): pause_match/resume_match are status-only transitions
that never mutate Score (FR-011)."""

from __future__ import annotations

import uuid

import pytest
from sqlmodel import Session

from src.services.match_service import create_match
from src.services.scoring_service import (
    MatchNotOngoingError,
    MatchNotPausedError,
    award_point,
    pause_match,
    resume_match,
)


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


def test_pause_preserves_score_state(db_session: Session) -> None:
    match = _new_match(db_session)
    award_point(db_session, match.id, "A", uuid.uuid4())
    award_point(db_session, match.id, "A", uuid.uuid4())

    result = pause_match(db_session, match.id)

    assert result["status"] == "PAUSED"
    assert result["score"]["points_a_display"] == "30"
    assert result["score"]["points_b_display"] == "Love"


def test_resume_restores_ongoing_without_altering_score(db_session: Session) -> None:
    match = _new_match(db_session)
    award_point(db_session, match.id, "A", uuid.uuid4())
    pause_match(db_session, match.id)

    result = resume_match(db_session, match.id)

    assert result["status"] == "ONGOING"
    assert result["score"]["points_a_display"] == "15"
    assert result["score"]["points_b_display"] == "Love"


def test_pause_rejected_when_not_ongoing(db_session: Session) -> None:
    match = _new_match(db_session)
    pause_match(db_session, match.id)

    with pytest.raises(MatchNotOngoingError):
        pause_match(db_session, match.id)


def test_resume_rejected_when_not_paused(db_session: Session) -> None:
    match = _new_match(db_session)

    with pytest.raises(MatchNotPausedError):
        resume_match(db_session, match.id)
