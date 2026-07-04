"""Contract test for POST /matches/{matchId}/end (T054): 200 success + 409
win-condition-not-met shape."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

CREATE_PAYLOAD = {
    "match_name": None,
    "team_a_name": "Team A",
    "team_b_name": "Team B",
    "team_a_players": ["Alice", "Ana"],
    "team_b_players": ["Bea", "Bella"],
    "match_type": "BEST_OF_1",
    "tie_break_enabled": True,
}


def _create_match(client: TestClient) -> str:
    response = client.post("/api/v1/matches", json=CREATE_PAYLOAD)
    assert response.status_code == 201
    return response.json()["id"]


def _award(client: TestClient, match_id: str, team: str) -> None:
    client.post(
        f"/api/v1/matches/{match_id}/points",
        json={"team": team, "client_request_id": str(uuid.uuid4())},
    )


def test_end_match_409_before_win_condition(client: TestClient) -> None:
    match_id = _create_match(client)

    response = client.post(f"/api/v1/matches/{match_id}/end")

    assert response.status_code == 409
    assert "detail" in response.json()


def test_end_match_200_after_win_condition(client: TestClient) -> None:
    match_id = _create_match(client)
    # BEST_OF_1: win 6 games straight (4 points each) to close the set/match.
    for _ in range(6):
        for _ in range(4):
            _award(client, match_id, "A")

    response = client.post(f"/api/v1/matches/{match_id}/end")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "COMPLETED"
