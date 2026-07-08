"""Pydantic request/response schemas mirroring contracts/openapi.yaml (T018)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, model_validator

from src.models.enums import MatchStatus, TeamSide
from src.scoring_engine.models import MatchType


class CreateMatchRequest(BaseModel):
    match_name: Optional[str] = Field(default=None, max_length=100)
    team_a_name: str = Field(min_length=1, max_length=50)
    team_b_name: str = Field(min_length=1, max_length=50)
    team_a_players: list[str] = Field(min_length=1, max_length=2)
    team_b_players: list[str] = Field(min_length=1, max_length=2)
    match_type: MatchType
    tie_break_enabled: bool

    @model_validator(mode="after")
    def _check_player_counts_match(self) -> "CreateMatchRequest":
        if len(self.team_a_players) != len(self.team_b_players):
            raise ValueError("team_a_players and team_b_players must have the same length")
        return self


class PointRequest(BaseModel):
    team: TeamSide
    client_request_id: uuid.UUID


class IdempotentActionRequest(BaseModel):
    client_request_id: uuid.UUID


class ServerSchema(BaseModel):
    team: TeamSide
    player_name: str


class ScoreStateSchema(BaseModel):
    points_a_display: str
    points_b_display: str
    games_a: int
    games_b: int
    sets_a: int
    sets_b: int
    is_tie_break: bool
    winner: Optional[TeamSide]
    server: Optional[ServerSchema]


class MatchSummary(BaseModel):
    id: uuid.UUID
    match_name: Optional[str]
    team_a_name: str
    team_b_name: str
    status: MatchStatus
    created_at: datetime


class SetScoreSchema(BaseModel):
    games_a: int
    games_b: int
    tie_break_loser_points: Optional[int]


class MatchDetail(MatchSummary):
    match_type: MatchType
    tie_break_enabled: bool
    team_a_players: list[str]
    team_b_players: list[str]
    score: ScoreStateSchema
    set_scores: list[SetScoreSchema]
