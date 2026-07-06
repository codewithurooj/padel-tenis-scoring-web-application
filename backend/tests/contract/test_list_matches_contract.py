"""Contract test for GET /matches (T059): unfiltered and status-filtered list shape."""

from __future__ import annotations

from fastapi.testclient import TestClient

VALID_PAYLOAD = {
    "match_name": "Friday Night League",
    "team_a_name": "Team A",
    "team_b_name": "Team B",
    "team_a_players": ["Alice", "Ana"],
    "team_b_players": ["Bea", "Bella"],
    "match_type": "BEST_OF_1",
    "tie_break_enabled": True,
}


def test_list_matches_unfiltered_shape(client: TestClient) -> None:
    created = client.post("/api/v1/matches", json=VALID_PAYLOAD).json()

    response = client.get("/api/v1/matches")

    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, list)
    match = next(m for m in body if m["id"] == created["id"])
    assert match["team_a_name"] == "Team A"
    assert match["team_b_name"] == "Team B"
    assert match["status"] == "ONGOING"
    assert "created_at" in match
    assert "score" not in match


def test_list_matches_status_filtered(client: TestClient) -> None:
    created = client.post("/api/v1/matches", json=VALID_PAYLOAD).json()

    response = client.get("/api/v1/matches", params={"status": "ONGOING"})
    assert response.status_code == 200
    ids = [m["id"] for m in response.json()]
    assert created["id"] in ids

    response = client.get("/api/v1/matches", params={"status": "COMPLETED"})
    assert response.status_code == 200
    ids = [m["id"] for m in response.json()]
    assert created["id"] not in ids
