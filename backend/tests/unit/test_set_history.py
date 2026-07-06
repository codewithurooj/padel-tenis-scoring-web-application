"""Unit tests for derive_set_scores (003 US3 T015).

Drives a real ScoringEngine through point sequences (never hand-crafts
ScoreEvent snapshots) so these tests exercise the actual engine's state
transitions, then asserts what derive_set_scores reconstructs from the
resulting event log — per research.md #4's algorithm.
"""

from __future__ import annotations

from src.scoring_engine.engine import ScoringEngine
from src.scoring_engine.models import MatchConfig, MatchType, Team
from src.scoring_engine.set_history import SetScore, derive_set_scores


def _play_straight_game(engine: ScoringEngine, winner: Team) -> None:
    """Awards 4 consecutive points to `winner`, winning exactly one game
    (only valid when called at a 0-0 point score, i.e. at a game boundary)."""
    for _ in range(4):
        engine.award_point(winner)


def test_straight_sets_no_tie_break() -> None:
    config = MatchConfig(match_type=MatchType.BEST_OF_3, tie_break_enabled=True)
    engine = ScoringEngine(config)

    # Set 1: Team A wins 6-4.
    for winner in [Team.B, Team.B, Team.B, Team.B, Team.A, Team.A, Team.A, Team.A, Team.A, Team.A]:
        _play_straight_game(engine, winner)

    # Set 2: Team A wins 6-3, clinching the BEST_OF_3 match 2-0.
    for winner in [Team.B, Team.B, Team.B, Team.A, Team.A, Team.A, Team.A, Team.A, Team.A]:
        _play_straight_game(engine, winner)

    assert derive_set_scores(list(engine.events)) == [
        SetScore(games_a=6, games_b=4, tie_break_loser_points=None),
        SetScore(games_a=6, games_b=3, tie_break_loser_points=None),
    ]


def test_tie_break_decided_set() -> None:
    config = MatchConfig(match_type=MatchType.BEST_OF_1, tie_break_enabled=True)
    engine = ScoringEngine(config)

    # Alternate game winners to reach exactly 6-6 without either side ever
    # holding a 2-game lead.
    for winner in [Team.A, Team.B] * 6:
        _play_straight_game(engine, winner)
    assert engine.state.is_tie_break is True

    # Tie-break: tie 5-5, then Team A wins the next two points (7-5).
    for _ in range(5):
        engine.award_point(Team.A)
        engine.award_point(Team.B)
    engine.award_point(Team.A)
    engine.award_point(Team.A)

    assert derive_set_scores(list(engine.events)) == [
        SetScore(games_a=7, games_b=6, tie_break_loser_points=5),
    ]


def test_in_progress_trailing_set_excluded() -> None:
    config = MatchConfig(match_type=MatchType.BEST_OF_3, tie_break_enabled=True)
    engine = ScoringEngine(config)

    # Set 1: Team A wins 6-4.
    for winner in [Team.B, Team.B, Team.B, Team.B, Team.A, Team.A, Team.A, Team.A, Team.A, Team.A]:
        _play_straight_game(engine, winner)

    # Start set 2 but don't finish it.
    engine.award_point(Team.B)
    engine.award_point(Team.B)

    assert derive_set_scores(list(engine.events)) == [
        SetScore(games_a=6, games_b=4, tie_break_loser_points=None),
    ]


def test_no_events_returns_empty_list() -> None:
    assert derive_set_scores([]) == []


def test_derive_set_scores_only_reads_score_state_never_player_data() -> None:
    """Structural: derive_set_scores takes only EngineScoreEvent/ScoreState —
    it has no parameter for player names or counts, so its output is
    identical for a singles or doubles match reaching the same score
    sequence (verified by signature/code review, matching FR-016's
    precedent in test_scoring_engine.py)."""
    config = MatchConfig(match_type=MatchType.BEST_OF_1, tie_break_enabled=True)
    engine = ScoringEngine(config)
    for winner in [Team.B, Team.B, Team.B, Team.B, Team.A, Team.A, Team.A, Team.A, Team.A, Team.A]:
        _play_straight_game(engine, winner)

    result = derive_set_scores(list(engine.events))
    assert result == [SetScore(games_a=6, games_b=4, tie_break_loser_points=None)]
