"""award_point, undo, pause, resume, end — engine rehydration boundary
(data-model.md "Rehydration"; ADR-0002)."""

from __future__ import annotations

import uuid

from sqlmodel import Session, select

from src.models import AppliedUndoRequest, Match, MatchStatus, Score, ScoreEvent, TeamSide
from src.scoring_engine.engine import ScoringEngine
from src.scoring_engine.models import MatchConfig
from src.scoring_engine.models import MatchStatus as EngineMatchStatus
from src.scoring_engine.models import ScoreEvent as EngineScoreEvent
from src.scoring_engine.models import ScoreState as EngineScoreState
from src.scoring_engine.models import Team as EngineTeam
from src.services.match_service import MatchNotFoundError, serialize_match_detail


class MatchNotOngoingError(RuntimeError):
    """Raised when a mutating action is attempted against a non-ONGOING match (FR-006)."""


class MatchNotWinnableError(RuntimeError):
    """Raised when end_match is called before the scoring-engine reports a win (FR-009)."""


class MatchNotPausedError(RuntimeError):
    """Raised when resume_match is called against a match that isn't PAUSED."""


def _snapshot_to_state(
    config: MatchConfig,
    *,
    points_a: int,
    points_b: int,
    games_a: int,
    games_b: int,
    sets_a: int,
    sets_b: int,
    is_tie_break: bool,
) -> EngineScoreState:
    status = EngineMatchStatus.ONGOING
    winner = None
    if sets_a >= config.sets_to_win:
        status = EngineMatchStatus.COMPLETED
        winner = EngineTeam.A
    elif sets_b >= config.sets_to_win:
        status = EngineMatchStatus.COMPLETED
        winner = EngineTeam.B

    return EngineScoreState(
        points_a=points_a,
        points_b=points_b,
        games_a=games_a,
        games_b=games_b,
        sets_a=sets_a,
        sets_b=sets_b,
        is_tie_break=is_tie_break,
        status=status,
        winner=winner,
    )


def _load_engine_for_match(session: Session, match: Match) -> ScoringEngine:
    """Reconstructs a ScoringEngine for `match` from its ScoreEvent rows, using each
    event's stored resulting_* snapshot rather than replaying award_point calls
    (data-model.md "Rehydration")."""
    config = MatchConfig(match_type=match.match_type, tie_break_enabled=match.tie_break_enabled)
    engine = ScoringEngine(config)

    rows = session.exec(
        select(ScoreEvent).where(ScoreEvent.match_id == match.id).order_by(ScoreEvent.sequence)
    ).all()

    events: list[EngineScoreEvent] = []
    state = engine.state
    for row in rows:
        state = _snapshot_to_state(
            config,
            points_a=row.resulting_points_a,
            points_b=row.resulting_points_b,
            games_a=row.resulting_games_a,
            games_b=row.resulting_games_b,
            sets_a=row.resulting_sets_a,
            sets_b=row.resulting_sets_b,
            is_tie_break=row.resulting_is_tie_break,
        )
        events.append(
            EngineScoreEvent(
                sequence=row.sequence, team=EngineTeam(row.team.value), resulting_state=state
            )
        )

    engine._events = events  # noqa: SLF001 (rehydration boundary, see data-model.md)
    engine._state = state if events else engine._initial_state  # noqa: SLF001
    return engine


def _overwrite_score(session: Session, match: Match, state: EngineScoreState) -> None:
    score = session.get(Score, match.id)
    assert score is not None
    score.points_a = state.points_a
    score.points_b = state.points_b
    score.games_a = state.games_a
    score.games_b = state.games_b
    score.sets_a = state.sets_a
    score.sets_b = state.sets_b
    score.is_tie_break = state.is_tie_break
    score.winner = TeamSide(state.winner.value) if state.winner else None
    session.add(score)


def _require_ongoing(match: Match) -> None:
    if match.status != MatchStatus.ONGOING:
        raise MatchNotOngoingError(f"Match {match.id} is not ONGOING (status={match.status})")


def _lock_match_row(session: Session, match_id: uuid.UUID) -> Match:
    """Takes a Postgres row lock on `match` for the duration of the caller's
    transaction, serializing concurrent mutations against the same match.

    Without this, two concurrent award_point calls can both rehydrate the same
    event log, compute the same next `sequence`, and both insert successfully
    (ScoreEvent has no unique constraint on (match_id, sequence)) — corrupting
    the ordered event log and silently dropping a point. The lock forces the
    second request to wait for the first to commit before it reads state.
    """
    match = session.exec(
        select(Match).where(Match.id == match_id).with_for_update()
    ).first()
    if match is None:
        raise MatchNotFoundError(f"No match with id {match_id}")
    return match


def award_point(
    session: Session, match_id: uuid.UUID, team: str, client_request_id: uuid.UUID
) -> dict:
    match = _lock_match_row(session, match_id)
    _require_ongoing(match)

    existing = session.exec(
        select(ScoreEvent).where(
            ScoreEvent.match_id == match_id,
            ScoreEvent.client_request_id == client_request_id,
        )
    ).first()
    if existing is not None:
        return serialize_match_detail(session, match)

    engine = _load_engine_for_match(session, match)
    sequence = len(engine.events)
    new_state = engine.award_point(EngineTeam(team))

    session.add(
        ScoreEvent(
            match_id=match.id,
            sequence=sequence,
            team=TeamSide(team),
            client_request_id=client_request_id,
            resulting_points_a=new_state.points_a,
            resulting_points_b=new_state.points_b,
            resulting_games_a=new_state.games_a,
            resulting_games_b=new_state.games_b,
            resulting_sets_a=new_state.sets_a,
            resulting_sets_b=new_state.sets_b,
            resulting_is_tie_break=new_state.is_tie_break,
        )
    )
    _overwrite_score(session, match, new_state)
    session.commit()

    return serialize_match_detail(session, match)


def undo(session: Session, match_id: uuid.UUID, client_request_id: uuid.UUID) -> dict:
    match = _lock_match_row(session, match_id)
    _require_ongoing(match)

    existing = session.get(AppliedUndoRequest, (match_id, client_request_id))
    if existing is not None:
        return serialize_match_detail(session, match)

    engine = _load_engine_for_match(session, match)
    had_events = bool(engine.events)
    last_event_row = None
    if had_events:
        last_sequence = engine.events[-1].sequence
        last_event_row = session.exec(
            select(ScoreEvent).where(
                ScoreEvent.match_id == match_id, ScoreEvent.sequence == last_sequence
            )
        ).one()

    new_state = engine.undo()

    if last_event_row is not None:
        session.delete(last_event_row)
    _overwrite_score(session, match, new_state)
    session.add(
        AppliedUndoRequest(
            match_id=match_id,
            client_request_id=client_request_id,
            resulting_sequence=engine.events[-1].sequence if engine.events else None,
        )
    )
    session.commit()

    return serialize_match_detail(session, match)


def pause_match(session: Session, match_id: uuid.UUID) -> dict:
    match = _lock_match_row(session, match_id)
    _require_ongoing(match)

    match.status = MatchStatus.PAUSED
    session.add(match)
    session.commit()

    return serialize_match_detail(session, match)


def resume_match(session: Session, match_id: uuid.UUID) -> dict:
    match = _lock_match_row(session, match_id)
    if match.status != MatchStatus.PAUSED:
        raise MatchNotPausedError(f"Match {match_id} is not PAUSED (status={match.status})")

    match.status = MatchStatus.ONGOING
    session.add(match)
    session.commit()

    return serialize_match_detail(session, match)


def end_match(session: Session, match_id: uuid.UUID) -> dict:
    match = _lock_match_row(session, match_id)
    _require_ongoing(match)

    engine = _load_engine_for_match(session, match)
    if engine.state.status != EngineMatchStatus.COMPLETED:
        raise MatchNotWinnableError(f"Match {match_id} has not reached a win condition yet")

    match.status = MatchStatus.COMPLETED
    session.add(match)
    session.commit()

    return serialize_match_detail(session, match)
