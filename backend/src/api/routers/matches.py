"""All /matches* endpoints (contracts/openapi.yaml)."""

from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from src.api.deps import get_session
from src.api.schemas import (
    CreateMatchRequest,
    IdempotentActionRequest,
    MatchDetail,
    MatchSummary,
    PointRequest,
)
from src.models import MatchStatus
from src.services.match_service import (
    MatchNotFoundError,
    MatchValidationError,
    create_match,
    get_match,
    list_matches,
)
from src.services.scoring_service import (
    MatchNotOngoingError,
    MatchNotPausedError,
    MatchNotWinnableError,
    award_point,
    end_match,
    pause_match,
    resume_match,
    undo,
)

router = APIRouter(prefix="/matches", tags=["matches"])


@router.post("", response_model=MatchDetail, status_code=201)
def create_match_route(
    payload: CreateMatchRequest, session: Session = Depends(get_session)
) -> dict:
    try:
        match = create_match(
            session,
            match_name=payload.match_name,
            team_a_name=payload.team_a_name,
            team_b_name=payload.team_b_name,
            team_a_players=payload.team_a_players,
            team_b_players=payload.team_b_players,
            match_type=payload.match_type.value,
            tie_break_enabled=payload.tie_break_enabled,
        )
    except MatchValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return get_match(session, match.id)


@router.get("", response_model=list[MatchSummary])
def list_matches_route(
    status: Optional[MatchStatus] = None, session: Session = Depends(get_session)
) -> list:
    matches = list_matches(session, status_filter=status)
    return [
        {
            "id": m.id,
            "match_name": m.match_name,
            "team_a_name": m.team_a_name,
            "team_b_name": m.team_b_name,
            "status": m.status,
            "created_at": m.created_at,
        }
        for m in matches
    ]


@router.get("/{matchId}", response_model=MatchDetail)
def get_match_route(matchId: uuid.UUID, session: Session = Depends(get_session)) -> dict:
    try:
        return get_match(session, matchId)
    except MatchNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{matchId}/points", response_model=MatchDetail)
def award_point_route(
    matchId: uuid.UUID, payload: PointRequest, session: Session = Depends(get_session)
) -> dict:
    try:
        return award_point(session, matchId, payload.team.value, payload.client_request_id)
    except MatchNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except MatchNotOngoingError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/{matchId}/undo", response_model=MatchDetail)
def undo_route(
    matchId: uuid.UUID, payload: IdempotentActionRequest, session: Session = Depends(get_session)
) -> dict:
    try:
        return undo(session, matchId, payload.client_request_id)
    except MatchNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except MatchNotOngoingError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/{matchId}/pause", response_model=MatchDetail)
def pause_match_route(matchId: uuid.UUID, session: Session = Depends(get_session)) -> dict:
    try:
        return pause_match(session, matchId)
    except MatchNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except MatchNotOngoingError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/{matchId}/resume", response_model=MatchDetail)
def resume_match_route(matchId: uuid.UUID, session: Session = Depends(get_session)) -> dict:
    try:
        return resume_match(session, matchId)
    except MatchNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except MatchNotPausedError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/{matchId}/end", response_model=MatchDetail)
def end_match_route(matchId: uuid.UUID, session: Session = Depends(get_session)) -> dict:
    try:
        return end_match(session, matchId)
    except MatchNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except (MatchNotOngoingError, MatchNotWinnableError) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
