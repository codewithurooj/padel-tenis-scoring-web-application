"""Integration test (T060): ongoing and completed matches are correctly split into
separate result sets by list_matches(status_filter)."""

from __future__ import annotations

import uuid

from sqlmodel import Session

from src.models import MatchStatus
from src.services.match_service import create_match, list_matches
from src.services.scoring_service import award_point, end_match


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


def test_list_matches_splits_ongoing_and_completed(db_session: Session) -> None:
    ongoing_match = _new_match(db_session)

    completed_match = _new_match(db_session)
    for _ in range(6):
        for _ in range(4):
            award_point(db_session, completed_match.id, "A", uuid.uuid4())
    end_match(db_session, completed_match.id)

    ongoing_results = list_matches(db_session, status_filter=MatchStatus.ONGOING)
    ongoing_ids = {m.id for m in ongoing_results}
    assert ongoing_match.id in ongoing_ids
    assert completed_match.id not in ongoing_ids

    completed_results = list_matches(db_session, status_filter=MatchStatus.COMPLETED)
    completed_ids = {m.id for m in completed_results}
    assert completed_match.id in completed_ids
    assert ongoing_match.id not in completed_ids


def test_list_matches_unfiltered_orders_by_created_at_desc(db_session: Session) -> None:
    first = _new_match(db_session)
    second = _new_match(db_session)

    results = list_matches(db_session)
    ids_in_order = [m.id for m in results if m.id in {first.id, second.id}]
    assert ids_in_order == [second.id, first.id]
