"""Integration test (T023): creating a match persists Match + 2 Teams + 4 Players
+ a zero-initialized Score, status ONGOING (data-model.md)."""

from __future__ import annotations

from sqlmodel import Session, select

from src.models import Match, Player, Score, Team
from src.services.match_service import create_match


def test_create_match_persists_full_graph(db_session: Session) -> None:
    match = create_match(
        db_session,
        match_name="Friday Night League",
        team_a_name="Team A",
        team_b_name="Team B",
        team_a_players=["Alice", "Ana"],
        team_b_players=["Bea", "Bella"],
        match_type="BEST_OF_3",
        tie_break_enabled=True,
    )

    persisted_match = db_session.get(Match, match.id)
    assert persisted_match is not None
    assert persisted_match.status.value == "ONGOING"
    assert persisted_match.team_a_name == "Team A"
    assert persisted_match.team_b_name == "Team B"

    teams = db_session.exec(select(Team).where(Team.match_id == match.id)).all()
    assert len(teams) == 2
    assert {t.side.value for t in teams} == {"A", "B"}

    team_ids = [t.id for t in teams]
    players = db_session.exec(select(Player).where(Player.team_id.in_(team_ids))).all()
    assert len(players) == 4
    assert {p.player_name for p in players} == {"Alice", "Ana", "Bea", "Bella"}

    score = db_session.get(Score, match.id)
    assert score is not None
    assert score.points_a == 0
    assert score.points_b == 0
    assert score.games_a == 0
    assert score.games_b == 0
    assert score.sets_a == 0
    assert score.sets_b == 0
    assert score.is_tie_break is False
    assert score.winner is None
