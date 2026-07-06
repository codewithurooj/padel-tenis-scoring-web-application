"""Contract test for POST /matches/{matchId}/pause and /resume (T065):
200 success shape + 409 wrong-status shape."""

from __future__ import annotations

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


def test_pause_match_200_shape(client: TestClient) -> None:
    match_id = _create_match(client)

    response = client.post(f"/api/v1/matches/{match_id}/pause")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "PAUSED"


def test_pause_match_409_when_already_paused(client: TestClient) -> None:
    match_id = _create_match(client)
    client.post(f"/api/v1/matches/{match_id}/pause")

    response = client.post(f"/api/v1/matches/{match_id}/pause")

    assert response.status_code == 409
    assert "detail" in response.json()


def test_resume_match_200_shape(client: TestClient) -> None:
    match_id = _create_match(client)
    client.post(f"/api/v1/matches/{match_id}/pause")

    response = client.post(f"/api/v1/matches/{match_id}/resume")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ONGOING"


def test_resume_match_409_when_not_paused(client: TestClient) -> None:
    match_id = _create_match(client)

    response = client.post(f"/api/v1/matches/{match_id}/resume")

    assert response.status_code == 409
    assert "detail" in response.json()
