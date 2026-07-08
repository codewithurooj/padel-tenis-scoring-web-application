"""Unit tests for derive_current_server (004 Foundational T003).

Drives a real ScoringEngine through point sequences (never hand-crafts
ScoreEvent snapshots) so these tests exercise the actual engine's state
transitions, then asserts what derive_current_server reconstructs from the
resulting event log — per research.md #1/#2's algorithm.
"""

from __future__ import annotations

from src.scoring_engine.engine import ScoringEngine
from src.scoring_engine.models import MatchConfig, MatchType, Team
from src.scoring_engine.serve import ServerSlot, derive_current_server


def _play_straight_game(engine: ScoringEngine, winner: Team) -> None:
    """Awards 4 consecutive points to `winner`, winning exactly one game
    (only valid when called at a 0-0 point score, i.e. at a game boundary)."""
    for _ in range(4):
        engine.award_point(winner)


# ---------------------------------------------------------------------------
# Singles: alternates every game, regardless of who wins each game.
# ---------------------------------------------------------------------------


def test_singles_game1_server_is_team_a() -> None:
    engine = ScoringEngine(MatchConfig(match_type=MatchType.BEST_OF_3, tie_break_enabled=True))
    assert derive_current_server(list(engine.events), is_doubles=False) == ServerSlot(Team.A, 0)


def test_singles_alternates_every_game_regardless_of_winner() -> None:
    engine = ScoringEngine(MatchConfig(match_type=MatchType.BEST_OF_3, tie_break_enabled=True))

    _play_straight_game(engine, Team.B)  # game 1 won by B; game 2 should serve = B
    assert derive_current_server(list(engine.events), is_doubles=False) == ServerSlot(Team.B, 0)

    _play_straight_game(engine, Team.B)  # game 2 won by B; game 3 should serve = A
    assert derive_current_server(list(engine.events), is_doubles=False) == ServerSlot(Team.A, 0)

    _play_straight_game(engine, Team.A)  # game 3 won by A; game 4 should serve = B
    assert derive_current_server(list(engine.events), is_doubles=False) == ServerSlot(Team.B, 0)


def test_singles_server_unchanged_mid_game() -> None:
    engine = ScoringEngine(MatchConfig(match_type=MatchType.BEST_OF_3, tie_break_enabled=True))
    engine.award_point(Team.A)
    engine.award_point(Team.B)
    assert derive_current_server(list(engine.events), is_doubles=False) == ServerSlot(Team.A, 0)


# ---------------------------------------------------------------------------
# Doubles: fixed A1 -> B1 -> A2 -> B2 -> repeat, one step per game.
# ---------------------------------------------------------------------------


def test_doubles_game1_server_is_team_a_player1() -> None:
    engine = ScoringEngine(MatchConfig(match_type=MatchType.BEST_OF_3, tie_break_enabled=True))
    assert derive_current_server(list(engine.events), is_doubles=True) == ServerSlot(Team.A, 0)


def test_doubles_full_rotation_cycle() -> None:
    engine = ScoringEngine(MatchConfig(match_type=MatchType.BEST_OF_3, tie_break_enabled=True))
    expected = [
        ServerSlot(Team.B, 0),  # after game 1 -> game 2 serves Team B's player 1
        ServerSlot(Team.A, 1),  # after game 2 -> game 3 serves Team A's player 2
        ServerSlot(Team.B, 1),  # after game 3 -> game 4 serves Team B's player 2
        ServerSlot(Team.A, 0),  # after game 4 -> game 5 serves Team A's player 1 (cycle repeats)
    ]
    for expected_slot in expected:
        _play_straight_game(engine, Team.A)  # winner is irrelevant to rotation
        assert derive_current_server(list(engine.events), is_doubles=True) == expected_slot


def test_doubles_rotation_continues_across_set_boundary() -> None:
    """Set 1 ends 6-4 (10 games) — the rotation must NOT reset to A1 at the
    start of set 2; it continues counting cumulative games (spec.md
    Assumptions: cross-set serve continuity)."""
    engine = ScoringEngine(MatchConfig(match_type=MatchType.BEST_OF_3, tie_break_enabled=True))
    for winner in [Team.B, Team.B, Team.B, Team.B, Team.A, Team.A, Team.A, Team.A, Team.A, Team.A]:
        _play_straight_game(engine, winner)

    # 10 games completed -> slot = 10 % 4 = 2 -> Team A's player 2 serves game 11.
    assert derive_current_server(list(engine.events), is_doubles=True) == ServerSlot(Team.A, 1)


# ---------------------------------------------------------------------------
# Tie-break: first point has a single server; every 2 points thereafter the
# server alternates, continuing the same rotation order established in the set.
# ---------------------------------------------------------------------------


def test_tiebreak_singles_first_point_continues_set_rotation() -> None:
    engine = ScoringEngine(MatchConfig(match_type=MatchType.BEST_OF_1, tie_break_enabled=True))
    for winner in [Team.A, Team.B] * 6:  # alternate winners -> reach 6-6
        _play_straight_game(engine, winner)
    assert engine.state.is_tie_break is True

    # 12 games completed -> base slot = 12 % 2 = 0 -> Team A serves point 1.
    assert derive_current_server(list(engine.events), is_doubles=False) == ServerSlot(Team.A, 0)


def test_tiebreak_singles_alternation_1_then_every_2() -> None:
    engine = ScoringEngine(MatchConfig(match_type=MatchType.BEST_OF_1, tie_break_enabled=True))
    for winner in [Team.A, Team.B] * 6:
        _play_straight_game(engine, winner)

    expected_by_points_played = {
        0: ServerSlot(Team.A, 0),  # about to serve point 1
        1: ServerSlot(Team.B, 0),  # server changed after exactly 1 point
        2: ServerSlot(Team.B, 0),  # points 2-3 same server
        3: ServerSlot(Team.A, 0),
        4: ServerSlot(Team.A, 0),  # points 4-5 same server
        5: ServerSlot(Team.B, 0),
        6: ServerSlot(Team.B, 0),  # points 6-7 same server
    }
    assert derive_current_server(list(engine.events), is_doubles=False) == expected_by_points_played[0]
    for points_played in range(1, 7):
        engine.award_point(Team.A if points_played % 2 == 1 else Team.B)
        assert (
            derive_current_server(list(engine.events), is_doubles=False)
            == expected_by_points_played[points_played]
        )


def test_tiebreak_doubles_continues_rotation_order() -> None:
    engine = ScoringEngine(MatchConfig(match_type=MatchType.BEST_OF_1, tie_break_enabled=True))
    for winner in [Team.A, Team.B] * 6:
        _play_straight_game(engine, winner)

    # 12 games completed -> base slot = 12 % 4 = 0 -> Team A's player 1 serves point 1.
    assert derive_current_server(list(engine.events), is_doubles=True) == ServerSlot(Team.A, 0)

    engine.award_point(Team.A)  # 1 point played -> server changes
    assert derive_current_server(list(engine.events), is_doubles=True) == ServerSlot(Team.B, 0)

    engine.award_point(Team.B)  # 2 points played -> still Team B's player 1 (2nd of the pair)
    assert derive_current_server(list(engine.events), is_doubles=True) == ServerSlot(Team.B, 0)

    engine.award_point(Team.A)  # 3 points played -> next pair: Team A's player 2
    assert derive_current_server(list(engine.events), is_doubles=True) == ServerSlot(Team.A, 1)


def test_next_set_after_tiebreak_resumes_ordinary_rotation() -> None:
    """The tie-break itself counts as exactly one game for rotation purposes
    once it concludes — verified against singles, where the winner of the
    tie-break also wins the set (engine resets games/points, increments sets)."""
    engine = ScoringEngine(MatchConfig(match_type=MatchType.BEST_OF_3, tie_break_enabled=True))
    for winner in [Team.A, Team.B] * 6:  # reach 6-6
        _play_straight_game(engine, winner)
    for _ in range(7):  # Team A wins the tie-break 7-0, and the set
        engine.award_point(Team.A)
    assert engine.state.sets_a == 1
    assert engine.state.games_a == 0 and engine.state.games_b == 0

    # 13 "games" completed (12 ordinary + 1 tie-break) -> slot = 13 % 2 = 1 -> Team B.
    assert derive_current_server(list(engine.events), is_doubles=False) == ServerSlot(Team.B, 0)


# ---------------------------------------------------------------------------
# Undo correctness: server must revert exactly as if the undone action never
# happened, across game, set, and tie-break boundaries.
# ---------------------------------------------------------------------------


def test_undo_across_game_boundary_reverts_server() -> None:
    engine = ScoringEngine(MatchConfig(match_type=MatchType.BEST_OF_3, tie_break_enabled=True))
    _play_straight_game(engine, Team.A)  # game 1 won -> game 2 serves Team B
    assert derive_current_server(list(engine.events), is_doubles=False) == ServerSlot(Team.B, 0)

    engine.undo()  # undo the game-winning point
    assert derive_current_server(list(engine.events), is_doubles=False) == ServerSlot(Team.A, 0)


def test_undo_across_set_boundary_reverts_server() -> None:
    engine = ScoringEngine(MatchConfig(match_type=MatchType.BEST_OF_3, tie_break_enabled=True))
    for winner in [Team.B, Team.B, Team.B, Team.B, Team.A, Team.A, Team.A, Team.A, Team.A, Team.A]:
        _play_straight_game(engine, winner)
    # 10 games completed, doubles slot = 10 % 4 = 2 -> Team A player 2.
    assert derive_current_server(list(engine.events), is_doubles=True) == ServerSlot(Team.A, 1)

    engine.undo()  # undo the set-winning point (last point of game 10)
    # Back to 9 games completed -> slot = 9 % 4 = 1 -> Team B player 1.
    assert derive_current_server(list(engine.events), is_doubles=True) == ServerSlot(Team.B, 0)


def test_undo_mid_tiebreak_reverts_server() -> None:
    engine = ScoringEngine(MatchConfig(match_type=MatchType.BEST_OF_1, tie_break_enabled=True))
    for winner in [Team.A, Team.B] * 6:
        _play_straight_game(engine, winner)

    engine.award_point(Team.A)  # 1 tie-break point played -> server = Team B
    engine.award_point(Team.B)  # 2 points played -> still Team B (points 2-3 pair)
    assert derive_current_server(list(engine.events), is_doubles=False) == ServerSlot(Team.B, 0)

    engine.undo()  # back to 1 point played
    assert derive_current_server(list(engine.events), is_doubles=False) == ServerSlot(Team.B, 0)

    engine.undo()  # back to 0 points played
    assert derive_current_server(list(engine.events), is_doubles=False) == ServerSlot(Team.A, 0)


def test_undo_at_very_first_point_reverts_to_initial_server() -> None:
    engine = ScoringEngine(MatchConfig(match_type=MatchType.BEST_OF_3, tie_break_enabled=True))
    engine.award_point(Team.A)
    engine.undo()
    assert derive_current_server(list(engine.events), is_doubles=False) == ServerSlot(Team.A, 0)
    assert derive_current_server(list(engine.events), is_doubles=True) == ServerSlot(Team.A, 0)


def test_no_events_returns_game1_server() -> None:
    assert derive_current_server([], is_doubles=False) == ServerSlot(Team.A, 0)
    assert derive_current_server([], is_doubles=True) == ServerSlot(Team.A, 0)
