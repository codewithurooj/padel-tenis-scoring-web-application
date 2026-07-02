"""Unit tests for the scoring engine (specs/001-scoring-engine).

FR / Edge Case -> test coverage map (SC-001, SC-002; T034):

FR-001 (track points/games/sets per team)       -> all tests (state assertions throughout)
FR-002 (Love/15/30/40 + Deuce/Advantage)        -> test_normal_point_progression,
                                                    test_deuce_entry_at_40_40,
                                                    test_advantage_for_either_team_from_deuce,
                                                    test_advantage_reverts_to_deuce_on_opponent_point
FR-003 (game win: 40 + 2-pt lead)               -> test_game_win_at_40_with_two_point_lead_resets_for_next_game,
                                                    test_advantage_then_same_team_point_wins_game
FR-004 (set win: 6 games win-by-2)              -> test_set_win_at_6_4_resets_games_and_increments_set_count,
                                                    test_no_set_win_at_6_5_continues_play
FR-005 (tie-break entry at 6-6 when enabled)    -> test_tie_break_triggers_at_6_6_when_enabled
FR-006 (6-6 uncapped when tie-break disabled)   -> test_no_tie_break_when_disabled_continues_normal_games_uncapped
FR-007 (numeric tie-break points)               -> test_tie_break_point_displays_as_numeral_not_tennis_points
FR-008 (tie-break win: 7+ win-by-2)             -> test_tie_break_win_at_7_5_wins_set,
                                                    test_tie_break_no_win_at_6_6_continues_to_7_6,
                                                    test_tie_break_extended_win_by_two_at_8_8_to_10_8
FR-009 (reset points/games, exit tie-break)     -> test_tie_break_win_resets_to_normal_scoring_for_next_set,
                                                    test_set_win_at_6_4_resets_games_and_increments_set_count
FR-010 (match win detection)                    -> test_best_of_1_match_completes_on_first_set_win,
                                                    test_best_of_3_match_completes_on_second_set_win
FR-011 (reject point award once completed)      -> test_award_point_is_noop_after_match_completed
FR-012 (ordered immutable event log)            -> test_undo_reverts_last_event_and_all_derived_fields,
                                                    test_twenty_consecutive_undos_restore_correct_historical_states
FR-013 (undo restores exact prior state)        -> test_undo_reverts_last_event_and_all_derived_fields,
                                                    test_undo_across_game_win_boundary_restores_prior_point_score,
                                                    test_undo_across_advantage_game_win_restores_advantage_state,
                                                    test_undo_during_tie_break_reverts_numeric_points
FR-014 (repeated consecutive undo)              -> test_twenty_consecutive_undos_restore_correct_historical_states
FR-015 (undo on empty log is a no-op)           -> test_undo_on_empty_log_is_noop
FR-016 (no direct state mutation)               -> structural: ScoreState/ScoreEvent/MatchConfig are frozen
                                                    dataclasses; ScoringEngine exposes state/events as read-only
                                                    properties with no setters (verified by code review, not a
                                                    single runtime test)
FR-017 (match config: best-of-1/3, tie-break)   -> test_best_of_1_match_completes_on_first_set_win (BEST_OF_1),
                                                    test_best_of_3_match_completes_on_second_set_win (BEST_OF_3),
                                                    test_tie_break_triggers_at_6_6_when_enabled,
                                                    test_no_tie_break_when_disabled_continues_normal_games_uncapped

Edge Cases (spec.md):
- Repeated Deuce/Advantage cycles          -> test_repeated_deuce_advantage_cycles_before_game_won
- Undo with no prior event                 -> test_undo_on_empty_log_is_noop
- Undo mid-tie-break                       -> test_undo_during_tie_break_reverts_numeric_points
- Undo crossing a game-win boundary        -> test_undo_across_game_win_boundary_restores_prior_point_score,
                                               test_undo_across_advantage_game_win_restores_advantage_state
- Point awarded after match completed      -> test_award_point_is_noop_after_match_completed
- 6-6 with tie-break disabled (advantage set) -> test_no_tie_break_when_disabled_continues_normal_games_uncapped

SC-003 (zero UI/transport dependency)  -> structural: engine.py/models.py import only `dataclasses`/`enum`/
                                           `typing` from the standard library (see imports below and in src/).
SC-004 (20+ consecutive undos, no corruption) -> test_twenty_consecutive_undos_restore_correct_historical_states
"""

from __future__ import annotations

import pytest

from src.scoring_engine import (
    MatchConfig,
    MatchStatus,
    MatchType,
    PointDisplay,
    ScoringEngine,
    Team,
)


def make_engine(
    match_type: MatchType = MatchType.BEST_OF_3,
    tie_break_enabled: bool = True,
) -> ScoringEngine:
    config = MatchConfig(match_type=match_type, tie_break_enabled=tie_break_enabled)
    return ScoringEngine(config)


def win_game(engine: ScoringEngine, team: Team) -> None:
    """Win exactly one normal-mode game outright (4-0) for `team`."""
    for _ in range(4):
        engine.award_point(team)


def enter_tie_break(engine: ScoringEngine) -> None:
    """Drive games to 6-6, putting a tie_break_enabled engine into tie-break mode."""
    for _ in range(6):
        win_game(engine, Team.A)
        win_game(engine, Team.B)


def win_set(engine: ScoringEngine, team: Team) -> None:
    """Win a set outright 6-0 for `team` (no tie-break, no opponent games)."""
    for _ in range(6):
        win_game(engine, team)


# ---------------------------------------------------------------------------
# User Story 1 - Point-by-point scoring with Deuce/Advantage (spec US1)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "points_awarded,expected_a,expected_b",
    [
        (1, PointDisplay.FIFTEEN, PointDisplay.LOVE),
        (2, PointDisplay.THIRTY, PointDisplay.LOVE),
        (3, PointDisplay.FORTY, PointDisplay.LOVE),
    ],
)
def test_normal_point_progression(points_awarded, expected_a, expected_b):
    """spec US1 AC1; FR-002: Love -> 15 -> 30 -> 40 for the scoring team only."""
    engine = make_engine()
    for _ in range(points_awarded):
        engine.award_point(Team.A)

    state = engine.state
    assert state.display_points(Team.A) == expected_a
    assert state.display_points(Team.B) == expected_b


def test_game_win_at_40_with_two_point_lead_resets_for_next_game():
    """spec US1 AC2; FR-003: 40-30 + point for leader wins the game and resets."""
    engine = make_engine()
    for _ in range(3):
        engine.award_point(Team.A)
    for _ in range(2):
        engine.award_point(Team.B)
    assert engine.state.display_points(Team.A) == PointDisplay.FORTY
    assert engine.state.display_points(Team.B) == PointDisplay.THIRTY

    engine.award_point(Team.A)

    state = engine.state
    assert state.games_a == 1
    assert state.games_b == 0
    assert state.points_a == 0
    assert state.points_b == 0
    assert state.display_points(Team.A) == PointDisplay.LOVE
    assert state.display_points(Team.B) == PointDisplay.LOVE


def test_deuce_entry_at_40_40():
    """spec US1 AC3; FR-002: 40-40 shows Deuce for both teams."""
    engine = make_engine()
    for _ in range(3):
        engine.award_point(Team.A)
    for _ in range(3):
        engine.award_point(Team.B)

    state = engine.state
    assert state.display_points(Team.A) == "Deuce"
    assert state.display_points(Team.B) == "Deuce"


@pytest.mark.parametrize("team,other", [(Team.A, Team.B), (Team.B, Team.A)])
def test_advantage_for_either_team_from_deuce(team, other):
    """spec US1 AC3: either team winning from deuce becomes Advantage for them."""
    engine = make_engine()
    for _ in range(3):
        engine.award_point(Team.A)
        engine.award_point(Team.B)

    engine.award_point(team)

    state = engine.state
    assert state.display_points(team) == f"Advantage {team.value}"
    assert state.display_points(other) == f"Advantage {team.value}"


def test_advantage_reverts_to_deuce_on_opponent_point():
    """spec US1 AC4; FR-002: Advantage A -> opponent point -> back to Deuce."""
    engine = make_engine()
    for _ in range(3):
        engine.award_point(Team.A)
        engine.award_point(Team.B)
    engine.award_point(Team.A)
    assert engine.state.display_points(Team.A) == "Advantage A"

    engine.award_point(Team.B)

    state = engine.state
    assert state.display_points(Team.A) == "Deuce"
    assert state.display_points(Team.B) == "Deuce"


def test_advantage_then_same_team_point_wins_game():
    """spec US1 AC5; FR-003: Advantage A -> Team A point -> game won for A."""
    engine = make_engine()
    for _ in range(3):
        engine.award_point(Team.A)
        engine.award_point(Team.B)
    engine.award_point(Team.A)  # Advantage A

    engine.award_point(Team.A)

    state = engine.state
    assert state.games_a == 1
    assert state.games_b == 0
    assert state.points_a == 0
    assert state.points_b == 0


def test_repeated_deuce_advantage_cycles_before_game_won():
    """spec US1 AC6; FR-002/FR-003: many Deuce<->Advantage cycles, then a clean win."""
    engine = make_engine()
    for _ in range(3):
        engine.award_point(Team.A)
        engine.award_point(Team.B)
    assert engine.state.display_points(Team.A) == "Deuce"

    # Cycle Deuce -> Advantage -> Deuce five times without a winner.
    for _ in range(5):
        engine.award_point(Team.A)
        assert engine.state.display_points(Team.A) == "Advantage A"
        engine.award_point(Team.B)
        assert engine.state.display_points(Team.A) == "Deuce"

    # Now let Team B win two consecutive points from Deuce.
    engine.award_point(Team.B)
    assert engine.state.display_points(Team.B) == "Advantage B"
    engine.award_point(Team.B)

    state = engine.state
    assert state.games_b == 1
    assert state.games_a == 0
    assert state.points_a == 0
    assert state.points_b == 0
    assert state.status == MatchStatus.ONGOING


# ---------------------------------------------------------------------------
# User Story 2 - Game-to-set progression and tie-break trigger (spec US2)
# ---------------------------------------------------------------------------


def test_set_win_at_6_4_resets_games_and_increments_set_count():
    """spec US2 AC1; FR-004: leading team wins the next game at 5-4 -> 6-4, set won."""
    engine = make_engine()
    for _ in range(5):
        win_game(engine, Team.A)
    for _ in range(4):
        win_game(engine, Team.B)
    assert engine.state.games_a == 5
    assert engine.state.games_b == 4
    assert engine.state.sets_a == 0

    win_game(engine, Team.A)

    state = engine.state
    assert state.sets_a == 1
    assert state.sets_b == 0
    assert state.games_a == 0
    assert state.games_b == 0


def test_no_set_win_at_6_5_continues_play():
    """spec US2 AC2; FR-004: 5-5 -> 6-5 is not yet a set win."""
    engine = make_engine()
    for _ in range(5):
        win_game(engine, Team.A)
        win_game(engine, Team.B)
    win_game(engine, Team.A)

    state = engine.state
    assert state.games_a == 6
    assert state.games_b == 5
    assert state.sets_a == 0
    assert state.status == MatchStatus.ONGOING


def test_tie_break_triggers_at_6_6_when_enabled():
    """spec US2 AC3; FR-005: 6-6 with tie_break_enabled switches to tie-break mode."""
    engine = make_engine(tie_break_enabled=True)
    for _ in range(6):
        win_game(engine, Team.A)
        win_game(engine, Team.B)

    state = engine.state
    assert state.games_a == 6
    assert state.games_b == 6
    assert state.is_tie_break is True
    assert state.sets_a == 0
    assert state.sets_b == 0
    assert state.points_a == 0
    assert state.points_b == 0


def test_no_tie_break_when_disabled_continues_normal_games_uncapped():
    """spec US2 AC4; FR-006: 6-6 with tie_break_enabled=False keeps playing normal games."""
    engine = make_engine(tie_break_enabled=False)
    for _ in range(6):
        win_game(engine, Team.A)
        win_game(engine, Team.B)

    state = engine.state
    assert state.games_a == 6
    assert state.games_b == 6
    assert state.is_tie_break is False
    assert state.status == MatchStatus.ONGOING

    win_game(engine, Team.A)
    win_game(engine, Team.B)

    state = engine.state
    assert state.games_a == 7
    assert state.games_b == 7
    assert state.is_tie_break is False


# ---------------------------------------------------------------------------
# User Story 3 - Tie-break scoring (spec US3)
# ---------------------------------------------------------------------------


def test_tie_break_point_displays_as_numeral_not_tennis_points():
    """spec US3 AC1; FR-007: tie-break points are numeric, not Love/15/30/40."""
    engine = make_engine(tie_break_enabled=True)
    enter_tie_break(engine)

    engine.award_point(Team.A)

    state = engine.state
    assert state.display_points(Team.A) == 1
    assert state.display_points(Team.B) == 0


def test_tie_break_win_at_7_5_wins_set():
    """spec US3 AC2; FR-008/FR-009: leading tie-break team wins at 7-5 -> set won."""
    engine = make_engine(tie_break_enabled=True)
    enter_tie_break(engine)
    for _ in range(5):
        engine.award_point(Team.A)
        engine.award_point(Team.B)
    engine.award_point(Team.A)  # 6-5

    engine.award_point(Team.A)  # 7-5, tie-break + set won

    state = engine.state
    assert state.sets_a == 1
    assert state.sets_b == 0
    assert state.games_a == 0
    assert state.games_b == 0
    assert state.points_a == 0
    assert state.points_b == 0
    assert state.is_tie_break is False


def test_tie_break_no_win_at_6_6_continues_to_7_6():
    """spec US3 AC3; FR-008: 6-6 -> 7-6 is not yet a win (needs 2-point lead)."""
    engine = make_engine(tie_break_enabled=True)
    enter_tie_break(engine)
    for _ in range(6):
        engine.award_point(Team.A)
        engine.award_point(Team.B)

    engine.award_point(Team.A)  # 7-6

    state = engine.state
    assert state.points_a == 7
    assert state.points_b == 6
    assert state.is_tie_break is True
    assert state.sets_a == 0


def test_tie_break_extended_win_by_two_at_8_8_to_10_8():
    """spec US3 AC4; FR-008: extended tie-break, win at first 2-point lead (10-8)."""
    engine = make_engine(tie_break_enabled=True)
    enter_tie_break(engine)
    for _ in range(8):
        engine.award_point(Team.A)
        engine.award_point(Team.B)

    engine.award_point(Team.A)  # 9-8, not yet won
    assert engine.state.is_tie_break is True
    assert engine.state.sets_a == 0

    engine.award_point(Team.A)  # 10-8, won

    state = engine.state
    assert state.sets_a == 1
    assert state.is_tie_break is False


def test_tie_break_win_resets_to_normal_scoring_for_next_set():
    """spec US3 AC5; FR-009: after a tie-break win, next set starts in normal mode."""
    engine = make_engine(tie_break_enabled=True)
    enter_tie_break(engine)
    for _ in range(7):
        engine.award_point(Team.A)  # 7-0, tie-break + set won

    assert engine.state.is_tie_break is False
    assert engine.state.sets_a == 1

    engine.award_point(Team.B)

    state = engine.state
    assert state.display_points(Team.B) == PointDisplay.FIFTEEN
    assert state.is_tie_break is False


# ---------------------------------------------------------------------------
# User Story 4 - Match completion and lockout (spec US4)
# ---------------------------------------------------------------------------


def test_best_of_1_match_completes_on_first_set_win():
    """spec US4 AC1; FR-010: best-of-1, first set win completes the match."""
    engine = make_engine(match_type=MatchType.BEST_OF_1)

    win_set(engine, Team.A)

    state = engine.state
    assert state.status == MatchStatus.COMPLETED
    assert state.winner == Team.A
    assert state.sets_a == 1


def test_best_of_3_match_completes_on_second_set_win():
    """spec US4 AC2; FR-010: best-of-3, second set win (2-1) completes the match."""
    engine = make_engine(match_type=MatchType.BEST_OF_3)

    win_set(engine, Team.A)
    assert engine.state.status == MatchStatus.ONGOING

    win_set(engine, Team.B)
    assert engine.state.status == MatchStatus.ONGOING

    win_set(engine, Team.A)

    state = engine.state
    assert state.status == MatchStatus.COMPLETED
    assert state.winner == Team.A
    assert state.sets_a == 2
    assert state.sets_b == 1


def test_award_point_is_noop_after_match_completed():
    """spec US4 AC3; FR-011: award_point after COMPLETED leaves state/events unchanged."""
    engine = make_engine(match_type=MatchType.BEST_OF_1)
    win_set(engine, Team.A)
    state_before = engine.state
    events_before = engine.events

    result = engine.award_point(Team.B)

    assert result == state_before
    assert engine.state == state_before
    assert engine.events == events_before


# ---------------------------------------------------------------------------
# User Story 5 - Undo last scoring action (spec US5)
# ---------------------------------------------------------------------------


def test_undo_reverts_last_event_and_all_derived_fields():
    """spec US5 AC1; FR-013: undo restores every field to the prior event's state."""
    engine = make_engine()
    engine.award_point(Team.A)
    state_after_first = engine.state
    engine.award_point(Team.B)

    result = engine.undo()

    assert result == state_after_first
    assert engine.state == state_after_first
    assert len(engine.events) == 1


def test_undo_on_empty_log_is_noop():
    """spec US5 AC2; FR-015: undo on an empty event log does not error or change state."""
    engine = make_engine()
    initial = engine.state

    result = engine.undo()

    assert result == initial
    assert engine.state == initial
    assert engine.events == ()


def test_undo_across_game_win_boundary_restores_prior_point_score():
    """spec US5 AC3; FR-013: undoing a game-winning point restores games AND points."""
    engine = make_engine()
    for _ in range(3):
        engine.award_point(Team.A)
    for _ in range(2):
        engine.award_point(Team.B)
    pre_win_state = engine.state  # 40-30
    engine.award_point(Team.A)  # wins the game
    assert engine.state.games_a == 1

    result = engine.undo()

    assert result == pre_win_state
    assert engine.state.games_a == 0
    assert engine.state.points_a == 3
    assert engine.state.points_b == 2


def test_undo_across_advantage_game_win_restores_advantage_state():
    """spec US5 AC3; FR-013: undo through a win-from-Advantage restores Advantage display."""
    engine = make_engine()
    for _ in range(3):
        engine.award_point(Team.A)
        engine.award_point(Team.B)
    engine.award_point(Team.A)  # Advantage A
    advantage_state = engine.state
    engine.award_point(Team.A)  # game won

    result = engine.undo()

    assert result == advantage_state
    assert engine.state.display_points(Team.A) == "Advantage A"


def test_undo_during_tie_break_reverts_numeric_points():
    """spec US5 AC4; FR-013: undo mid-tie-break reverts the numeric point count."""
    engine = make_engine(tie_break_enabled=True)
    enter_tie_break(engine)
    engine.award_point(Team.A)  # 1-0
    mid_state = engine.state
    engine.award_point(Team.A)  # 2-0

    result = engine.undo()

    assert result == mid_state
    assert engine.state.points_a == 1
    assert engine.state.is_tie_break is True
    assert engine.state.display_points(Team.A) == 1


def test_twenty_consecutive_undos_restore_correct_historical_states():
    """spec US5 AC5; FR-014; SC-004: 20+ consecutive undos match earlier history exactly."""
    engine = make_engine(tie_break_enabled=True)
    history = [engine.state]
    for i in range(25):
        team = Team.A if i % 2 == 0 else Team.B
        engine.award_point(team)
        history.append(engine.state)
    assert len(engine.events) == 25

    for i in range(1, 21):
        result = engine.undo()
        expected = history[25 - i]
        assert result == expected
        assert engine.state == expected
