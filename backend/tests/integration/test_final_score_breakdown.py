"""Integration test (003 US3 T016): driving a real match through point-award
calls to completion (including one tie-break set) against real Postgres,
asserting GET /matches/{id}'s set_scores matches the actual sets played, and
that set_scores is empty for ONGOING/PAUSED matches."""

from __future__ import annotations

import uuid

from sqlmodel import Session

from src.models import TeamSide
from src.services.match_service import create_match, get_match
from src.services.scoring_service import award_point, end_match, pause_match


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


def _play_straight_game(db_session: Session, match_id, winner: TeamSide) -> None:
    for _ in range(4):
        award_point(db_session, match_id, winner.value, uuid.uuid4())


def test_set_scores_empty_for_ongoing_and_paused(db_session: Session) -> None:
    match = _new_match(db_session)
    award_point(db_session, match.id, "A", uuid.uuid4())

    ongoing = get_match(db_session, match.id)
    assert ongoing["set_scores"] == []

    pause_match(db_session, match.id)
    paused = get_match(db_session, match.id)
    assert paused["set_scores"] == []


def test_set_scores_matches_actual_sets_played_including_tie_break(
    db_session: Session,
) -> None:
    match = _new_match(db_session, match_type="BEST_OF_1")

    # Alternate game winners to reach exactly 6-6 without either side ever
    # holding a 2-game lead, then decide the tie-break 7-5 for Team A.
    for winner in [TeamSide.A, TeamSide.B] * 6:
        _play_straight_game(db_session, match.id, winner)

    for _ in range(5):
        award_point(db_session, match.id, "A", uuid.uuid4())
        award_point(db_session, match.id, "B", uuid.uuid4())
    award_point(db_session, match.id, "A", uuid.uuid4())
    award_point(db_session, match.id, "A", uuid.uuid4())

    end_match(db_session, match.id)

    detail = get_match(db_session, match.id)
    assert detail["status"] == "COMPLETED"
    assert detail["set_scores"] == [
        {"games_a": 7, "games_b": 6, "tie_break_loser_points": 5}
    ]
