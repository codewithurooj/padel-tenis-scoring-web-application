"""Contract test for POST /matches (T022): 201 success shape + 422 validation-error shape."""

from __future__ import annotations

from fastapi.testclient import TestClient

VALID_PAYLOAD = {
    "match_name": "Friday Night League",
    "team_a_name": "Team A",
    "team_b_name": "Team B",
    "team_a_players": ["Alice", "Ana"],
    "team_b_players": ["Bea", "Bella"],
    "match_type": "BEST_OF_3",
    "tie_break_enabled": True,
}


def test_create_match_201_shape(client: TestClient) -> None:
    response = client.post("/api/v1/matches", json=VALID_PAYLOAD)

    assert response.status_code == 201
    body = response.json()
    assert body["team_a_name"] == "Team A"
    assert body["team_b_name"] == "Team B"
    assert body["team_a_players"] == ["Alice", "Ana"]
    assert body["team_b_players"] == ["Bea", "Bella"]
    assert body["match_type"] == "BEST_OF_3"
    assert body["tie_break_enabled"] is True
    assert body["status"] == "ONGOING"
    assert "id" in body
    assert "created_at" in body
    score = body["score"]
    assert score["points_a_display"] == "Love"
    assert score["points_b_display"] == "Love"
    assert score["games_a"] == 0
    assert score["games_b"] == 0
    assert score["sets_a"] == 0
    assert score["sets_b"] == 0
    assert score["is_tie_break"] is False
    assert score["winner"] is None
    assert score["server"] == {"team": "A", "player_name": "Alice"}


def test_create_match_422_missing_field(client: TestClient) -> None:
    payload = {**VALID_PAYLOAD, "team_a_name": ""}
    response = client.post("/api/v1/matches", json=payload)

    assert response.status_code == 422
    assert "detail" in response.json()
