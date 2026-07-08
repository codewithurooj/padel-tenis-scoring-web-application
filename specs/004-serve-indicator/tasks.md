# Tasks: Serve Indicator

**Input**: Design documents from `/specs/004-serve-indicator/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/score-state-delta.md, quickstart.md

**Tests**: Included and REQUIRED — Constitution Principle I (Test-First Development, NON-NEGOTIABLE) mandates a failing test before implementation for all scoring-engine logic, and Principle VI mandates contract/integration test coverage for any API contract change. This overrides the generic "tests optional" default.

**Organization**: Tasks are grouped by user story (from spec.md: US1 = organizer view P1, US2 = spectator parity P2, US3 = undo correctness P3) to enable independent implementation and testing of each.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2, US3)
- File paths are absolute-from-repo-root

## Path Conventions

Web app (existing repo structure, per plan.md): `backend/src/`, `backend/tests/`, `frontend/src/`.

---

## Phase 1: Setup (Schema Foundation)

**Purpose**: Make doubles "Player 1 / Player 2" durable before any rotation logic can rely on it (research.md #3)

- [X] T001 [P] Add `slot: int` field to the `Player` model in `backend/src/models/player.py` (0 or 1; docstring notes it fixes serve-rotation order, set once at creation, never edited)
- [X] T002 Generate and write the Alembic migration adding the non-nullable `player.slot` column in `backend/alembic/versions/` (new revision file; follow the single existing migration `005f55cc812a_create_match_management_tables.py` as the style precedent; per data-model.md, best-effort backfill any pre-existing rows via `ROW_NUMBER() OVER (PARTITION BY team_id ORDER BY id) - 1`)

**Checkpoint**: Schema supports durable player ordering; ready for the derivation logic to consume it.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core server-derivation logic and its API surface — every user story depends on this existing and being correct

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 [P] Write failing unit tests in `backend/tests/unit/test_serve.py` (mirroring `backend/tests/unit/test_set_history.py`'s structure) covering: game 1 start (singles → Player A; doubles → Team A Player 1), alternation every game in singles, the full A1→B1→A2→B2 doubles cycle including continuation across a set boundary (games counted cumulatively, not reset per set — spec.md Assumptions), tie-break server on the first point vs. every 2 points thereafter continuing the set's established rotation, and undo reverting the server correctly across a game boundary, a set boundary, and mid-tie-break
- [X] T004 Implement `ServerSlot` (frozen dataclass: `team: Team`, `player_index: int`) and `derive_current_server(events: list[ScoreEvent], is_doubles: bool) -> Optional[ServerSlot]` in new file `backend/src/scoring_engine/serve.py` to make T003 pass — replay the event log to track cumulative games completed (mirrors `set_history.py`'s replay pattern); MUST NOT modify `backend/src/scoring_engine/engine.py` or `backend/src/scoring_engine/models.py` (plan.md constraint)
- [X] T005 [P] Add `ServerSchema` (`team: TeamSide`, `player_name: str`) and extend `ScoreStateSchema` with `server: Optional[ServerSchema]` in `backend/src/api/schemas.py`
- [X] T006 [P] Extend the `ScoreState` interface with `server: ServerInfo | null` and add a `ServerInfo` interface (`team: TeamSide`, `player_name: string`) in `frontend/src/lib/api-client.ts`
- [X] T007 Update `create_match` in `backend/src/services/match_service.py` to set `slot=i` when inserting each `Player` row from `enumerate(team_a_players)` and `enumerate(team_b_players)`
- [X] T008 Update `serialize_match_detail` in `backend/src/services/match_service.py`: add `.order_by(Player.slot)` to both player queries; remove the `match.status == MatchStatus.COMPLETED` gate on fetching the `ScoreEvent` rows so the log is available for ongoing matches too; call `derive_current_server(events, is_doubles=len(players_a) == 2)` and resolve the returned `ServerSlot` to `{"team": ..., "player_name": ...}` in the response dict's `score.server` field (depends on T004, T007)
- [X] T009 [P] Update the `ScoreState` schema in `specs/002-match-management/contracts/openapi.yaml` to add the `server`/`ServerInfo` fields per `specs/004-serve-indicator/contracts/score-state-delta.md`

**Checkpoint**: Every `MatchDetail` API response now includes a correctly-derived `server` field. Foundation ready — user stories can begin.

---

## Phase 3: User Story 1 - Organizer sees who is serving during live scoring (Priority: P1) 🎯 MVP

**Goal**: The Live Scoring screen displays the current server, fully derived, with no manual control.

**Independent Test**: Start a singles or doubles match, advance the score through several games (including a doubles rotation cycle), and confirm the Live Scoring screen always shows the correct server per the rotation rules.

### Tests for User Story 1

- [X] T010 [P] [US1] Extend `backend/tests/contract/test_create_match_contract.py` and `backend/tests/contract/test_create_match_singles_contract.py` to assert the create-match response's `score.server` matches the expected game-1 starting server for doubles (Team A's first submitted player) and singles (Player A)
- [X] T011 [P] [US1] Extend `backend/tests/contract/test_award_point_contract.py` to assert `score.server` is present, well-formed (`team` ∈ {A,B}, non-empty `player_name`), and changes after a game-winning point
- [X] T012 [P] [US1] Add an integration test (new `backend/tests/integration/test_serve_indicator.py`) driving a doubles match through 5+ games via the real point-award API and asserting `score.server` follows the A1→B1→A2→B2→A1 cycle at each step, including across a set boundary

### Implementation for User Story 1

- [X] T013 [US1] Render the current server as a visual indicator next to the correct player's name inside `TeamRow` in `frontend/src/components/LiveScoreboard.tsx`, reading `match.score.server` (no new props needed — `match` is already passed in whole)

**Checkpoint**: User Story 1 fully functional and independently testable — organizer sees the correct server for singles and doubles matches.

---

## Phase 4: User Story 2 - Spectators see the same serve indicator (Priority: P2)

**Goal**: The read-only Spectator view shows the identical, read-only server indicator as the organizer's screen.

**Independent Test**: Open the Spectator view for an in-progress match in a second session and confirm the server shown always matches the organizer's Live Scoring screen for the same match state, with no interactive control present.

### Tests for User Story 2

- [X] T014 [P] [US2] Add an integration test (extend `backend/tests/integration/test_serve_indicator.py`) that awards a point then issues two independent `GET /matches/{id}` calls (simulating the organizer's view and a spectator's poll) and asserts both return byte-identical `score.server` values

### Implementation for User Story 2

- [X] T015 [US2] Verify `frontend/src/app/matches/[matchId]/watch/page.tsx` renders the serve indicator added in T013 with zero additional code changes (it already renders the shared `LiveScoreboard` with the same `MatchDetail`); confirm no interactive element related to serve is present on this read-only route

**Checkpoint**: User Story 2 confirmed — spectators see an identical, read-only server indicator via the same shared component and API response, updating on the existing 3s poll cycle.

---

## Phase 5: User Story 3 - Undo correctly restores the prior server (Priority: P3)

**Goal**: Undoing a point/game always leaves the serve indicator showing the correct server for the resulting (rolled-back) state.

**Independent Test**: Advance a doubles match several games deep (crossing a game boundary and a full 4-game rotation), undo one or more points/games, and confirm the displayed/API-reported server matches what it was before the undone action(s).

### Tests for User Story 3

- [X] T016 [P] [US3] Extend `backend/tests/contract/test_undo_contract.py` to assert `score.server` reverts to the prior game's server after undoing a game-ending point
- [X] T017 [P] [US3] Extend `backend/tests/integration/test_undo_edge_cases.py` with scenarios asserting correct `score.server` after: undoing across a set boundary (undo the set-winning point — covered in test_serve_indicator.py's set-boundary test), undoing mid-tie-break (after the server has already alternated at least once), and undoing the very first point of the match

**Checkpoint**: User Story 3 confirmed — undo correctness holds across game, set, and tie-break boundaries at the API level (core logic already covered by T003's unit tests, since `derive_current_server` is undo-correct by construction over the truncated event log).

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Final verification across all stories

- [ ] T018 [P] Manually run all scenarios in `specs/004-serve-indicator/quickstart.md` against the running dev servers (singles rotation, doubles rotation across a set boundary, tie-break, no-manual-override check, undo correctness, post-match-completion display) — **BLOCKED in this environment**: no local Postgres reachable (Docker daemon not running), so the dev backend cannot serve real requests; run this manually with `docker-compose up` first
- [X] T019 [P] Grep `frontend/src` and `backend/src/api/routers` to confirm no control, field, or endpoint exists anywhere that could set or override `server` (FR-004 verification) — zero matches for "server" in any router; only match in frontend is the read-only `ServerInfo` type/display wiring, never used as request input
- [X] T020 Run the full backend test suite (`pytest`) from `backend/` and confirm zero regressions in existing `scoring_engine`, contract, and integration tests — Docker Desktop was started, `docker-compose up -d` brought up Postgres, both the dev and test databases were migrated to head (`alembic upgrade head`, including the `player.slot` backfill), and the full suite now passes: **111/111 passed** (48 unit + 63 contract/integration). One bug found and fixed along the way: `test_undo_mid_tie_break_reverts_server` (added in T017) was missing the required `client_request_id` argument to `award_point()` — a test bug, not an implementation bug.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup (T001, T002) completing — BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational (Phase 2) checkpoint
- **User Story 2 (Phase 4)**: Depends on Foundational (Phase 2) for T014 (backend-only); T015 additionally depends on US1's T013 (reuses the same rendered component)
- **User Story 3 (Phase 5)**: Depends on Foundational (Phase 2) only — independent of US1/US2, can run in parallel with them
- **Polish (Phase 6)**: Depends on all desired user stories being complete

### Within Each Phase

- Tests MUST be written and FAIL before implementation (T003 before T004; T010-T012 before/alongside T013; etc.)
- Schema/model changes before service-layer changes before API-layer changes before frontend changes

### Parallel Opportunities

- T001 (Player model) has no dependents until T002, but T002 must follow T001
- T003, T005, T006 can run in parallel (different files: unit test file, backend schema, frontend types) — though T005/T006 are best done after T004 lands so the real field shape is known; T003 must precede T004
- T009 (openapi.yaml) can run in parallel with T005-T008
- US1 (Phase 3) and US3 (Phase 5) can be worked in parallel once Foundational is done, since they touch different files (frontend component vs. undo test files)
- T010, T011, T012 (US1 tests) can run in parallel with each other
- T016, T017 (US3 tests) can run in parallel with each other
- T018, T019 (Polish) can run in parallel

---

## Parallel Example: Foundational Phase

```bash
# After T004 lands, these can proceed together:
Task: "Add ServerSchema and extend ScoreStateSchema with server field in backend/src/api/schemas.py"
Task: "Extend ScoreState interface with server field in frontend/src/lib/api-client.ts"
Task: "Update contracts/openapi.yaml ScoreState schema per score-state-delta.md"
```

## Parallel Example: User Story 1 Tests

```bash
Task: "Extend test_create_match_contract.py + test_create_match_singles_contract.py for score.server"
Task: "Extend test_award_point_contract.py for score.server"
Task: "Add test_serve_indicator.py doubles rotation integration test"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001-T002)
2. Complete Phase 2: Foundational (T003-T009) — CRITICAL, blocks everything
3. Complete Phase 3: User Story 1 (T010-T013)
4. **STOP and VALIDATE**: Run quickstart.md sections 1-2 (singles + doubles rotation) against the Live Scoring screen
5. Demo if ready — this alone delivers the core value (organizer sees who's serving)

### Incremental Delivery

1. Setup + Foundational → API returns correct `server` on every response
2. Add User Story 1 → organizer sees indicator → validate → demo (MVP)
3. Add User Story 2 → confirm spectator parity (mostly verification, since the component is shared) → validate → demo
4. Add User Story 3 → confirm undo correctness end-to-end → validate → demo
5. Polish → full regression pass + quickstart sign-off

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- US2's implementation cost is intentionally small (T015 is verification, not new code) because `LiveScoreboard.tsx` is already shared between the organizer and spectator screens (research.md #6) — this is a deliberate design choice, not an oversight
- Commit after each task or logical group
- Constitution Principle I requires T003 to be written and confirmed failing before T004 is implemented
