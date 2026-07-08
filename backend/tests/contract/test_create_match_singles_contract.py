"""Contract test for POST /matches singles support (003 US2 T007):
accepts 1-player (singles) and 2-player (doubles) team arrays, rejects a
request where the two arrays' lengths differ."""

from __future__ import annotations

from fastapi.testclient import TestClient

BASE_PAYLOAD = {
    "match_name": "Friday Night League",
    "team_a_name": "Team A",
    "team_b_name": "Team B",
    "match_type": "BEST_OF_3",
    "tie_break_enabled": True,
}


def test_create_match_singles_201_shape(client: TestClient) -> None:
    payload = {
        **BASE_PAYLOAD,
        "team_a_players": ["Alice"],
        "team_b_players": ["Bea"],
    }
    response = client.post("/api/v1/matches", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["team_a_players"] == ["Alice"]
    assert body["team_b_players"] == ["Bea"]
    assert body["score"]["server"] == {"team": "A", "player_name": "Alice"}


def test_create_match_doubles_still_201(client: TestClient) -> None:
    payload = {
        **BASE_PAYLOAD,
        "team_a_players": ["Alice", "Ana"],
        "team_b_players": ["Bea", "Bella"],
    }
    response = client.post("/api/v1/matches", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["team_a_players"] == ["Alice", "Ana"]
    assert body["team_b_players"] == ["Bea", "Bella"]
    assert body["score"]["server"] == {"team": "A", "player_name": "Alice"}


def test_create_match_422_mismatched_player_counts(client: TestClient) -> None:
    payload = {
        **BASE_PAYLOAD,
        "team_a_players": ["Alice"],
        "team_b_players": ["Bea", "Bella"],
    }
    response = client.post("/api/v1/matches", json=payload)

    assert response.status_code == 422
    assert "detail" in response.json()


def test_create_match_422_zero_players(client: TestClient) -> None:
    payload = {
        **BASE_PAYLOAD,
        "team_a_players": [],
        "team_b_players": [],
    }
    response = client.post("/api/v1/matches", json=payload)

    assert response.status_code == 422


def test_create_match_422_three_players(client: TestClient) -> None:
    payload = {
        **BASE_PAYLOAD,
        "team_a_players": ["Alice", "Ana", "Amy"],
        "team_b_players": ["Bea", "Bella", "Bree"],
    }
    response = client.post("/api/v1/matches", json=payload)

    assert response.status_code == 422
