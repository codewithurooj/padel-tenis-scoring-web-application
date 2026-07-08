"""Contract test for POST /matches/{matchId}/undo (T043)."""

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


def test_undo_200_reverts_last_point(client: TestClient) -> None:
    match_id = _create_match(client)
    client.post(
        f"/api/v1/matches/{match_id}/points",
        json={"team": "A", "client_request_id": str(uuid.uuid4())},
    )

    response = client.post(
        f"/api/v1/matches/{match_id}/undo",
        json={"client_request_id": str(uuid.uuid4())},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["score"]["points_a_display"] == "Love"


def test_undo_reverts_server_after_game_ending_point(client: TestClient) -> None:
    match_id = _create_match(client)

    for _ in range(4):
        response = client.post(
            f"/api/v1/matches/{match_id}/points",
            json={"team": "A", "client_request_id": str(uuid.uuid4())},
        )
    assert response.json()["score"]["games_a"] == 1
    assert response.json()["score"]["server"] == {"team": "B", "player_name": "Bea"}

    response = client.post(
        f"/api/v1/matches/{match_id}/undo",
        json={"client_request_id": str(uuid.uuid4())},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["score"]["games_a"] == 0
    assert body["score"]["server"] == {"team": "A", "player_name": "Alice"}


def test_undo_409_when_not_ongoing(client: TestClient, db_session: Session) -> None:
    match_id = _create_match(client)
    match = db_session.get(Match, uuid.UUID(match_id))
    assert match is not None
    match.status = MatchStatus.COMPLETED
    db_session.add(match)
    db_session.commit()

    response = client.post(
        f"/api/v1/matches/{match_id}/undo",
        json={"client_request_id": str(uuid.uuid4())},
    )

    assert response.status_code == 409
    assert "detail" in response.json()
