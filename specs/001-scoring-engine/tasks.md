# Tasks: Scoring Engine

**Input**: Design documents from `/specs/001-scoring-engine/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/scoring-engine-interface.md, quickstart.md

**Tests**: NOT optional for this feature. Constitution Principle I (Test-First Development,
NON-NEGOTIABLE) and plan.md's Constitution Check both require a failing unit test before
each rule's implementation. Every user-story phase below is ordered test-task(s) → failing
→ implementation task(s), per strict Red-Green-Refactor.

**Organization**: Tasks are grouped by user story (US1–US5, spec.md priorities). All tests
and implementation live in the two files declared by plan.md's Project Structure —
`backend/src/scoring_engine/{models.py,engine.py}` and
`backend/tests/unit/test_scoring_engine.py` — so genuine `[P]` parallelism is rare here
(most tasks touch a shared file in a required order). This is expected for a single
cohesive state machine and is called out explicitly rather than forcing artificial
parallel-file splits.

## Path Conventions

Per plan.md Project Structure (web app, single-library layout pre-positioned under `backend/`):
- `backend/src/scoring_engine/__init__.py`, `models.py`, `engine.py`
- `backend/tests/unit/test_scoring_engine.py`

---

## Phase 1: Setup

**Purpose**: Initialize the backend library project (no framework — stdlib + pytest only, per plan.md Technical Context)

- [X] T001 Create directory structure `backend/src/scoring_engine/` and `backend/tests/unit/` with empty `__init__.py` files, per plan.md Project Structure
- [X] T002 [P] Create `backend/pyproject.toml` declaring the package and `pytest` as the sole dev dependency (plan.md: "None beyond the standard library... `pytest` as a dev/test dependency")
- [X] T003 [P] Configure pytest in `backend/pyproject.toml` (or `backend/pytest.ini`) with `testpaths = tests` so `pytest` runs cleanly from `backend/` per quickstart.md

**Checkpoint**: `cd backend && pytest` runs (0 tests collected yet, no errors)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Data model shared by every user story (data-model.md). No scoring logic yet — plain structures and the engine skeleton only.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Define `Team`, `MatchType`, `MatchStatus`, `PointDisplay` enums in `backend/src/scoring_engine/models.py` (data-model.md Enums)
- [X] T005 Define frozen `MatchConfig` dataclass (`match_type`, `tie_break_enabled`, derived `sets_to_win`) in `backend/src/scoring_engine/models.py` (data-model.md; FR-017) — depends on T004
- [X] T006 Define frozen `ScoreState` dataclass (`points_a/b`, `games_a/b`, `sets_a/b`, `is_tie_break`, `status`, `winner`) plus `display_points(team)` derived method in `backend/src/scoring_engine/models.py` (data-model.md; FR-001, FR-002, FR-007) — depends on T005
- [X] T007 Define frozen `ScoreEvent` dataclass (`sequence`, `team`, `resulting_state`) in `backend/src/scoring_engine/models.py` (data-model.md; FR-012) — depends on T006
- [X] T008 Create `ScoringEngine` class skeleton in `backend/src/scoring_engine/engine.py`: `__init__(config)` sets initial state (Love-Love, 0-0 games, 0-0 sets, `is_tie_break=False`, `status=ONGOING`, empty event log) and exposes read-only `state`/`events` properties, per `contracts/scoring-engine-interface.md` — depends on T004–T007
- [X] T009 Export `ScoringEngine`, `MatchConfig`, `MatchType`, `Team`, `MatchStatus`, `ScoreState`, `ScoreEvent` from `backend/src/scoring_engine/__init__.py` (plan.md Project Structure) — depends on T008

**Checkpoint**: Foundation ready — engine constructs with correct initial state; no `award_point`/`undo` logic exists yet; all subsequent phases build on this.

---

## Phase 3: User Story 1 - Point-by-point scoring with Deuce/Advantage (Priority: P1) 🎯 MVP

**Goal**: `award_point` correctly drives Love→15→30→40, Deuce/Advantage, and normal game-win detection.

**Independent Test**: Feed a sequence of point-award calls and assert point/game state at each step, including a full deuce → advantage → deuce → advantage → game-won loop (spec US1 Independent Test).

### Tests for User Story 1 (write first; MUST fail before implementation)

- [X] T010 [US1] Write failing parametrized tests for normal point progression Love→15→30→40 in `backend/tests/unit/test_scoring_engine.py` (spec US1 AC1; FR-002)
- [X] T011 [US1] Write failing test for game-win detection at 40 + 2-point lead, including points/nothing-else reset for the next game in `backend/tests/unit/test_scoring_engine.py` (spec US1 AC2; FR-003) — depends on T010 (same file)
- [X] T012 [US1] Write failing tests for Deuce entry (40-40), Advantage for either team, Advantage→Deuce on opponent point, and Advantage→game-won, including multiple repeated Deuce/Advantage cycles before a winner in `backend/tests/unit/test_scoring_engine.py` (spec US1 AC3–AC6; FR-002) — depends on T011 (same file)

### Implementation for User Story 1

- [X] T013 [US1] Implement normal-mode point progression (Love/15/30/40) in `award_point()` in `backend/src/scoring_engine/engine.py` — depends on T010, T008
- [X] T014 [US1] Implement Deuce/Advantage state handling and game-win detection/reset in `award_point()` in `backend/src/scoring_engine/engine.py` — depends on T011, T012, T013

**Checkpoint**: US1 tests pass. A single game can be played correctly end-to-end (no sets/tie-break/undo yet) — smallest usable MVP slice.

---

## Phase 4: User Story 2 - Game-to-set progression and tie-break trigger (Priority: P1)

**Goal**: Game wins accumulate into set wins (6 games, win by 2), and 6-6 correctly branches into tie-break (if enabled) or uncapped advantage play (if disabled).

**Independent Test**: Drive the engine through game-win events to 6-4 (set won) and separately to 6-6 (tie-break triggered), asserting state after each (spec US2 Independent Test).

### Tests for User Story 2 (write first; MUST fail before implementation)

- [X] T015 [US2] Write failing tests for set-win detection at 6-4 (games reset to 0-0, set count +1) and non-win continuation at 6-5 in `backend/tests/unit/test_scoring_engine.py` (spec US2 AC1–AC2; FR-004) — depends on T014 (same file)
- [X] T016 [US2] Write failing tests for tie-break entry at 6-6 when `tie_break_enabled=True`, and uncapped normal-game continuation at 6-6 when `tie_break_enabled=False` in `backend/tests/unit/test_scoring_engine.py` (spec US2 AC3–AC4; FR-005, FR-006) — depends on T015 (same file)

### Implementation for User Story 2

- [X] T017 [US2] Implement set-win detection (6+ games, 2-game lead) with games reset in `award_point()` in `backend/src/scoring_engine/engine.py` — depends on T015, T014
- [X] T018 [US2] Implement 6-6 branch: set `is_tie_break=True` when enabled; otherwise continue normal games uncapped (FR-006) in `backend/src/scoring_engine/engine.py` — depends on T016, T017

**Checkpoint**: US1 + US2 pass together. Sets progress correctly; tie-break correctly triggers or is skipped per configuration.

---

## Phase 5: User Story 3 - Tie-break scoring (Priority: P1)

**Goal**: While `is_tie_break=True`, points are numeric (not Love/15/30/40), first to 7 win by 2, and winning resets to normal scoring for the next set.

**Independent Test**: Drive a tie-break to 7-5 (won) and to 8-6 after a 6-6/7-7/8-8 extension, asserting correct win-by-2 behavior (spec US3 Independent Test).

### Tests for User Story 3 (write first; MUST fail before implementation)

- [X] T019 [US3] Write failing tests for numeric point display in tie-break mode and win at 7-5 in `backend/tests/unit/test_scoring_engine.py` (spec US3 AC1–AC2; FR-007, FR-008) — depends on T018 (same file)
- [X] T020 [US3] Write failing tests for non-win continuation at 6-6→7-6 and extended win-by-2 at 8-8→10-8 in `backend/tests/unit/test_scoring_engine.py` (spec US3 AC3–AC4; FR-008) — depends on T019 (same file)
- [X] T021 [US3] Write failing test that winning a tie-break wins the set and resets `is_tie_break=False` with normal scoring for the next set in `backend/tests/unit/test_scoring_engine.py` (spec US3 AC5; FR-009) — depends on T020 (same file)

### Implementation for User Story 3

- [X] T022 [US3] Implement numeric tie-break point progression and win detection (7+, 2-point lead) in `award_point()` in `backend/src/scoring_engine/engine.py` — depends on T019, T020, T018
- [X] T023 [US3] Implement tie-break win → set win → `is_tie_break` reset for the next set in `backend/src/scoring_engine/engine.py` — depends on T021, T022, T017

**Checkpoint**: US1–US3 pass together. Full single-set scoring (normal + tie-break) is correct.

---

## Phase 6: User Story 4 - Match completion and lockout (Priority: P1)

**Goal**: Match ends when a team reaches the configured number of sets; further scoring is rejected.

**Independent Test**: Complete a best-of-3 match 2-1 in sets and assert the engine rejects further point-award actions once match status is "completed" (spec US4 Independent Test).

### Tests for User Story 4 (write first; MUST fail before implementation)

- [X] T024 [US4] Write failing tests for best-of-1 match completion (1 set win → COMPLETED + winner set) and best-of-3 match completion (2 set wins → COMPLETED + winner set) in `backend/tests/unit/test_scoring_engine.py` (spec US4 AC1–AC2; FR-010) — depends on T023 (same file)
- [X] T025 [US4] Write failing test asserting `award_point()` is a no-op (state and event log unchanged) once `status == COMPLETED` in `backend/tests/unit/test_scoring_engine.py` (spec US4 AC3; FR-011) — depends on T024 (same file)

### Implementation for User Story 4

- [X] T026 [US4] Implement match-win detection (`sets_to_win` reached → `status=COMPLETED`, `winner` set) in `backend/src/scoring_engine/engine.py` — depends on T024, T023
- [X] T027 [US4] Implement `award_point()` rejection/no-op guard when `status == COMPLETED` in `backend/src/scoring_engine/engine.py` — depends on T025, T026

**Checkpoint**: US1–US4 pass together. Full match lifecycle (points→games→sets→match, lockout) is correct without undo — a complete, playable engine.

---

## Phase 7: User Story 5 - Undo last scoring action (Priority: P2)

**Goal**: `undo()` reverts exactly one `ScoreEvent`, restoring prior derived state exactly, repeatably, via snapshot-restore (ADR-0001 / research.md Decision 1).

**Independent Test**: Record 10+ mixed events (including a game win, a deuce loop, and a tie-break point), undo 5 in a row, and assert state matches what it was 5 events back (spec US5 Independent Test).

### Tests for User Story 5 (write first; MUST fail before implementation)

- [X] T028 [US5] Write failing tests for undo reverting exactly one event (points, games, sets, `is_tie_break`, `status` all restored) and for undo on an empty event log being a no-op in `backend/tests/unit/test_scoring_engine.py` (spec US5 AC1–AC2; FR-013, FR-015) — depends on T027 (same file)
- [X] T029 [US5] Write failing test for undo across a game-win boundary, restoring exact prior point score including Deuce/Advantage state in `backend/tests/unit/test_scoring_engine.py` (spec US5 AC3; FR-013) — depends on T028 (same file)
- [X] T030 [US5] Write failing test for undo during an in-progress tie-break correctly reverting numeric tie-break points (not tennis-style points) in `backend/tests/unit/test_scoring_engine.py` (spec US5 AC4; FR-013) — depends on T029 (same file)
- [X] T031 [US5] Write failing test for 20 consecutive undo operations against a sufficiently long event log with no state corruption (SC-004) in `backend/tests/unit/test_scoring_engine.py` (spec US5 AC5; FR-014) — depends on T030 (same file)

### Implementation for User Story 5

- [X] T032 [US5] Implement `undo()` per ADR-0001/research.md Decision 1: pop the last `ScoreEvent`, restore `state` to the new-last event's `resulting_state` (or initial state if the log is now empty); no-op if the log was already empty (FR-013, FR-014, FR-015) in `backend/src/scoring_engine/engine.py` — depends on T028–T031, T027

**Checkpoint**: All five user stories pass together. The scoring engine is feature-complete per spec.md.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Verify coverage guarantees (SC-001, SC-002) and validate the engine as a standalone library (SC-003) before `002-match-management` depends on it.

- [X] T033 [P] Add module-level docstrings to `backend/src/scoring_engine/__init__.py`, `models.py`, and `engine.py` summarizing the public contract per `contracts/scoring-engine-interface.md`
- [X] T034 Cross-check that every FR-001–FR-017 in `specs/001-scoring-engine/spec.md` and every listed Edge Case has at least one corresponding test in `backend/tests/unit/test_scoring_engine.py`; record the mapping as a comment block at the top of the test file (SC-001, SC-002)
- [X] T035 Run `cd backend && pytest tests/unit/test_scoring_engine.py -v` and confirm 100% pass with zero skips
- [X] T036 Execute the manual smoke test in `specs/001-scoring-engine/quickstart.md` (Python REPL) and check off its Acceptance checklist

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational only
- **User Story 2 (Phase 4)**: Depends on Foundational + US1 (needs game-win events to reach set boundaries) — not independently implementable before US1 exists, but independently *testable* per its own acceptance scenarios
- **User Story 3 (Phase 5)**: Depends on US2 (needs the 6-6 tie-break branch to exist)
- **User Story 4 (Phase 6)**: Depends on US2/US3 (needs set-win events to reach match completion)
- **User Story 5 (Phase 7)**: Depends on US1–US4 (undo must correctly revert every kind of state transition they introduce)
- **Polish (Phase 8)**: Depends on all user stories being complete

**Note on independence**: Unlike a typical multi-endpoint feature, these user stories form one continuous state machine (points→games→sets→tie-break→match→undo) operating on two shared files. "Independently testable" here (per each story's Independent Test) means each story has its own self-contained assertions and acceptance scenarios — not that stories can be implemented out of order. They MUST be implemented sequentially, P1→P1→P1→P1→P2, exactly as prioritized in spec.md.

### Within Each User Story

- Tests MUST be written and confirmed FAILING before implementation (Constitution Principle I, NON-NEGOTIABLE)
- All tests for a story land in the same shared test file, in sequence (no cross-story file conflicts since each story's tests are appended, not rewritten)
- Implementation tasks follow their story's tests directly

### Parallel Opportunities

- T002 and T003 (Setup phase: dependency manifest vs. pytest config) can run in parallel — different files
- T033 (docstrings) can run in parallel with T034/T035/T036 (verification) since it touches different files
- Everything else is intentionally sequential: `models.py`, `engine.py`, and the single test file are shared, ordered dependencies by design (small, cohesive engine — see Constitution Principle III, Simplicity)

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1 (T010–T014)
4. **STOP and VALIDATE**: `pytest` passes for all US1 cases; a single game can be scored correctly end-to-end
5. This is the smallest slice that proves the core scoring math is right before building sets/tie-break/match/undo on top of it

### Incremental Delivery (matches spec.md priority order)

1. Setup + Foundational → engine constructs, no logic yet
2. US1 → single game scoring correct (MVP)
3. US2 → sets + tie-break trigger correct
4. US3 → tie-break scoring correct → full single-set-through-tie-break engine
5. US4 → match completion + lockout correct → complete, playable engine
6. US5 → undo correct → feature-complete per spec.md
7. Polish → coverage verified, quickstart validated, ready for `002-match-management` to depend on

Each step is independently `pytest`-verifiable before moving to the next; do not start a phase's implementation tasks until that phase's tests are written and observed failing.
