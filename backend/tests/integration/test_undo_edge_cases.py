"""Integration test (T045): undo is a no-op when the event log is empty, and 409 when
the match is not ONGOING."""

from __future__ import annotations

import uuid

import pytest
from sqlmodel import Session

from src.models import MatchStatus
from src.services.match_service import create_match
from src.services.scoring_service import MatchNotOngoingError, award_point, undo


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


def test_undo_at_very_first_point_reverts_to_initial_server(db_session: Session) -> None:
    match = _new_match(db_session)
    award_point(db_session, match.id, "A", uuid.uuid4())

    result = undo(db_session, match.id, uuid.uuid4())

    assert result["score"]["points_a_display"] == "Love"
    assert result["score"]["server"] == {"team": "A", "player_name": "Alice"}


def test_undo_mid_tie_break_reverts_server(db_session: Session) -> None:
    match = _new_match(db_session)
    # Alternate game winners to reach exactly 6-6 without a 2-game lead.
    for winner in ["A", "B"] * 6:
        for _ in range(4):
            result = award_point(db_session, match.id, winner, uuid.uuid4())
    assert result["score"]["is_tie_break"] is True

    # 12 games completed -> base slot = 0 -> Team A (Alice) serves point 1.
    result = award_point(db_session, match.id, "A", uuid.uuid4())  # 1 tie-break point played
    assert result["score"]["server"] == {"team": "B", "player_name": "Bea"}
    result = award_point(db_session, match.id, "B", uuid.uuid4())  # 2 points played -> still Team B
    assert result["score"]["server"] == {"team": "B", "player_name": "Bea"}

    result = undo(db_session, match.id, uuid.uuid4())  # back to 1 point played
    assert result["score"]["server"] == {"team": "B", "player_name": "Bea"}

    result = undo(db_session, match.id, uuid.uuid4())  # back to 0 points played
    assert result["score"]["server"] == {"team": "A", "player_name": "Alice"}


@pytest.mark.parametrize("status", [MatchStatus.PAUSED, MatchStatus.COMPLETED])
def test_undo_rejected_when_not_ongoing(db_session: Session, status: MatchStatus) -> None:
    match = _new_match(db_session)
    match.status = status
    db_session.add(match)
    db_session.commit()

    with pytest.raises(MatchNotOngoingError):
        undo(db_session, match.id, uuid.uuid4())
