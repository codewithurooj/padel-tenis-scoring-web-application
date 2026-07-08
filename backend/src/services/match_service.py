"""create_match, get_match, list_matches (data-model.md; FR-001-FR-004, FR-009)."""

from __future__ import annotations

import uuid
from typing import Optional

from sqlmodel import Session, select

from src.models import Match, MatchStatus, Player, Score, ScoreEvent, Team, TeamSide
from src.scoring_engine.engine import ScoringEngine
from src.scoring_engine.models import MatchConfig, MatchType
from src.scoring_engine.models import MatchStatus as EngineMatchStatus
from src.scoring_engine.models import ScoreEvent as EngineScoreEvent
from src.scoring_engine.models import ScoreState as EngineScoreState
from src.scoring_engine.models import Team as EngineTeam
from src.scoring_engine.serve import derive_current_server
from src.scoring_engine.set_history import derive_set_scores


class MatchValidationError(ValueError):
    """Raised when a create-match request is missing a required field (FR-004)."""


class MatchNotFoundError(LookupError):
    """Raised when no Match exists for a given id."""


def create_match(
    session: Session,
    *,
    match_name: Optional[str],
    team_a_name: str,
    team_b_name: str,
    team_a_players: list[str],
    team_b_players: list[str],
    match_type: str,
    tie_break_enabled: bool,
) -> Match:
    required_fields = {
        "team_a_name": team_a_name,
        "team_b_name": team_b_name,
        **{f"team_a_players[{i}]": p for i, p in enumerate(team_a_players)},
        **{f"team_b_players[{i}]": p for i, p in enumerate(team_b_players)},
    }
    for field_name, value in required_fields.items():
        if not value or not value.strip():
            raise MatchValidationError(f"{field_name} is required")

    match = Match(
        match_name=match_name,
        team_a_name=team_a_name.strip(),
        team_b_name=team_b_name.strip(),
        match_type=MatchType(match_type),
        tie_break_enabled=tie_break_enabled,
        status=MatchStatus.ONGOING,
    )
    session.add(match)
    session.flush()

    team_a = Team(match_id=match.id, team_name=match.team_a_name, side=TeamSide.A)
    team_b = Team(match_id=match.id, team_name=match.team_b_name, side=TeamSide.B)
    session.add(team_a)
    session.add(team_b)
    session.flush()

    for slot, player_name in enumerate(team_a_players):
        session.add(Player(team_id=team_a.id, player_name=player_name.strip(), slot=slot))
    for slot, player_name in enumerate(team_b_players):
        session.add(Player(team_id=team_b.id, player_name=player_name.strip(), slot=slot))

    engine = ScoringEngine(
        MatchConfig(match_type=MatchType(match_type), tie_break_enabled=tie_break_enabled)
    )
    initial = engine.state
    session.add(
        Score(
            match_id=match.id,
            points_a=initial.points_a,
            points_b=initial.points_b,
            games_a=initial.games_a,
            games_b=initial.games_b,
            sets_a=initial.sets_a,
            sets_b=initial.sets_b,
            is_tie_break=initial.is_tie_break,
            winner=None,
        )
    )

    session.commit()
    session.refresh(match)
    return match


def get_match_row(session: Session, match_id: uuid.UUID) -> Match:
    match = session.get(Match, match_id)
    if match is None:
        raise MatchNotFoundError(f"No match with id {match_id}")
    return match


def serialize_match_detail(session: Session, match: Match) -> dict:
    """Loads Teams + Players + Score for `match` and serializes to the MatchDetail shape."""
    teams = session.exec(select(Team).where(Team.match_id == match.id)).all()
    team_a = next(t for t in teams if t.side == TeamSide.A)
    team_b = next(t for t in teams if t.side == TeamSide.B)
    players_a = session.exec(
        select(Player).where(Player.team_id == team_a.id).order_by(Player.slot)
    ).all()
    players_b = session.exec(
        select(Player).where(Player.team_id == team_b.id).order_by(Player.slot)
    ).all()
    score = session.get(Score, match.id)
    assert score is not None

    engine_state = EngineScoreState(
        points_a=score.points_a,
        points_b=score.points_b,
        games_a=score.games_a,
        games_b=score.games_b,
        sets_a=score.sets_a,
        sets_b=score.sets_b,
        is_tie_break=score.is_tie_break,
        status=EngineMatchStatus.COMPLETED if score.winner else EngineMatchStatus.ONGOING,
        winner=EngineTeam(score.winner.value) if score.winner else None,
    )

    def _display(team: EngineTeam) -> str:
        value = engine_state.display_points(team)
        return value.value if hasattr(value, "value") else str(value)

    rows = session.exec(
        select(ScoreEvent).where(ScoreEvent.match_id == match.id).order_by(ScoreEvent.sequence)
    ).all()
    events = [
        EngineScoreEvent(
            sequence=row.sequence,
            team=EngineTeam(row.team.value),
            resulting_state=EngineScoreState(
                points_a=row.resulting_points_a,
                points_b=row.resulting_points_b,
                games_a=row.resulting_games_a,
                games_b=row.resulting_games_b,
                sets_a=row.resulting_sets_a,
                sets_b=row.resulting_sets_b,
                is_tie_break=row.resulting_is_tie_break,
                status=EngineMatchStatus.ONGOING,
                winner=None,
            ),
        )
        for row in rows
    ]

    set_scores: list[dict] = []
    if match.status == MatchStatus.COMPLETED:
        set_scores = [
            {
                "games_a": s.games_a,
                "games_b": s.games_b,
                "tie_break_loser_points": s.tie_break_loser_points,
            }
            for s in derive_set_scores(events)
        ]

    is_doubles = len(players_a) == 2
    server_slot = derive_current_server(events, is_doubles=is_doubles)
    server_players = players_a if server_slot.team is EngineTeam.A else players_b
    server = {
        "team": TeamSide(server_slot.team.value),
        "player_name": server_players[server_slot.player_index].player_name,
    }

    return {
        "id": match.id,
        "match_name": match.match_name,
        "team_a_name": match.team_a_name,
        "team_b_name": match.team_b_name,
        "status": match.status,
        "created_at": match.created_at,
        "match_type": match.match_type,
        "tie_break_enabled": match.tie_break_enabled,
        "team_a_players": [p.player_name for p in players_a],
        "team_b_players": [p.player_name for p in players_b],
        "score": {
            "points_a_display": _display(EngineTeam.A),
            "points_b_display": _display(EngineTeam.B),
            "games_a": score.games_a,
            "games_b": score.games_b,
            "sets_a": score.sets_a,
            "sets_b": score.sets_b,
            "is_tie_break": score.is_tie_break,
            "winner": score.winner,
            "server": server,
        },
        "set_scores": set_scores,
    }


def get_match(session: Session, match_id: uuid.UUID) -> dict:
    match = get_match_row(session, match_id)
    return serialize_match_detail(session, match)


def list_matches(session: Session, status_filter: Optional[MatchStatus] = None) -> list[Match]:
    query = select(Match).order_by(Match.created_at.desc())
    if status_filter is not None:
        query = query.where(Match.status == status_filter)
    return list(session.exec(query).all())
