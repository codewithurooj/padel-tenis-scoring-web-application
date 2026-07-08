"""Contract test for POST /matches/{matchId}/points (T033): 200 success + 409 non-ongoing shape."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient
from sqlmodel import Session

from src.models import Match, MatchStatus

CREATE_PAYLOAD = {
    "match_name": None,
    "team_a_name": "Team A",
    "team_b_name": "Team B",
    "team_a_players": ["Alice", "Ana"],
    "team_b_players": ["Bea", "Bella"],
    "match_type": "BEST_OF_3",
    "tie_break_enabled": True,
}


def _create_match(client: TestClient) -> str:
    response = client.post("/api/v1/matches", json=CREATE_PAYLOAD)
    assert response.status_code == 201
    return response.json()["id"]


def test_award_point_200_shape(client: TestClient) -> None:
    match_id = _create_match(client)

    response = client.post(
        f"/api/v1/matches/{match_id}/points",
        json={"team": "A", "client_request_id": str(uuid.uuid4())},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["score"]["points_a_display"] == "15"
    assert body["score"]["points_b_display"] == "Love"
    assert body["score"]["server"] == {"team": "A", "player_name": "Alice"}


def test_award_point_server_changes_after_game_win(client: TestClient) -> None:
    match_id = _create_match(client)

    for _ in range(4):
        response = client.post(
            f"/api/v1/matches/{match_id}/points",
            json={"team": "A", "client_request_id": str(uuid.uuid4())},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["score"]["games_a"] == 1
    assert body["score"]["server"]["team"] in ("A", "B")
    assert body["score"]["server"]["player_name"]
    # Game 1 -> Team A Player 1; game 2 should now serve Team B Player 1.
    assert body["score"]["server"] == {"team": "B", "player_name": "Bea"}


def test_award_point_422_invalid_team(client: TestClient) -> None:
    match_id = _create_match(client)

    response = client.post(
        f"/api/v1/matches/{match_id}/points",
        json={"team": "Z", "client_request_id": str(uuid.uuid4())},
    )
    assert response.status_code == 422
    assert "detail" in response.json()


def test_award_point_409_when_not_ongoing(client: TestClient, db_session: Session) -> None:
    match_id = _create_match(client)
    match = db_session.get(Match, uuid.UUID(match_id))
    assert match is not None
    match.status = MatchStatus.COMPLETED
    db_session.add(match)
    db_session.commit()

    response = client.post(
        f"/api/v1/matches/{match_id}/points",
        json={"team": "A", "client_request_id": str(uuid.uuid4())},
    )

    assert response.status_code == 409
    assert "detail" in response.json()
