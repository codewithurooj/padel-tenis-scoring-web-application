"""Integration test (003 US2 T008): creating a singles match persists exactly
1 Player row per Team (2 total), status ONGOING, zeroed Score."""

from __future__ import annotations

from sqlmodel import Session, select

from src.models import Match, Player, Score, Team
from src.services.match_service import create_match


def test_create_singles_match_persists_one_player_per_team(db_session: Session) -> None:
    match = create_match(
        db_session,
        match_name="Singles Showdown",
        team_a_name="Team A",
        team_b_name="Team B",
        team_a_players=["Alice"],
        team_b_players=["Bea"],
        match_type="BEST_OF_3",
        tie_break_enabled=True,
    )

    persisted_match = db_session.get(Match, match.id)
    assert persisted_match is not None
    assert persisted_match.status.value == "ONGOING"

    teams = db_session.exec(select(Team).where(Team.match_id == match.id)).all()
    assert len(teams) == 2

    team_ids = [t.id for t in teams]
    players = db_session.exec(select(Player).where(Player.team_id.in_(team_ids))).all()
    assert len(players) == 2
    assert {p.player_name for p in players} == {"Alice", "Bea"}

    score = db_session.get(Score, match.id)
    assert score is not None
    assert score.games_a == 0
    assert score.games_b == 0
    assert score.sets_a == 0
    assert score.sets_b == 0
    assert score.winner is None
