"""Integration test (T024): a missing required field (any team/player name) is rejected
with no partial Match/Team/Player rows persisted (FR-004)."""

from __future__ import annotations

import pytest
from sqlmodel import Session, select

from src.models import Match
from src.services.match_service import MatchValidationError, create_match

BASE_KWARGS = dict(
    match_name=None,
    team_a_name="Team A",
    team_b_name="Team B",
    team_a_players=["Alice", "Ana"],
    team_b_players=["Bea", "Bella"],
    match_type="BEST_OF_3",
    tie_break_enabled=True,
)


@pytest.mark.parametrize(
    "overrides",
    [
        {"team_a_name": ""},
        {"team_b_name": "   "},
        {"team_a_players": ["Alice", ""]},
        {"team_b_players": ["", "Bella"]},
    ],
)
def test_create_match_rejects_missing_required_field(
    db_session: Session, overrides: dict
) -> None:
    kwargs = {**BASE_KWARGS, **overrides}

    with pytest.raises(MatchValidationError):
        create_match(db_session, **kwargs)

    assert db_session.exec(select(Match)).all() == []
