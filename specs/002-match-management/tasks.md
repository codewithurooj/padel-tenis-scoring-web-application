# Tasks: Match Management

**Input**: Design documents from `/specs/002-match-management/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/openapi.yaml, quickstart.md
**ADR**: history/adr/0002-scoring-action-idempotency-model.md (point/undo retry-safety design)

**Tests**: REQUIRED for this feature (not optional). Constitution Principle I mandates TDD
for all business logic touching the scoring-engine boundary; Principle VI mandates a
contract test for every API contract and an integration test for every state transition
crossing the scoring-engine boundary; spec.md SC-003 explicitly requires integration tests
against real persistence, not mocks. Every contract/integration test below MUST be written
and MUST fail before its corresponding implementation task, per Principle I's
Red-Green-Refactor mandate.

**Organization**: Tasks are grouped by user story (spec.md priorities P1–P3) to enable
independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no unresolved dependency)
- **[Story]**: Which user story this task belongs to (US1–US7)
- File paths are exact and relative to the repository root

## Path Conventions (Web application — see plan.md Project Structure)

- Backend: `backend/src/{models,services,api}/`, `backend/tests/{contract,integration}/`
- Frontend: `frontend/src/{app,components,lib}/`, `frontend/tests/{unit,e2e}/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Bootstrap both the backend and frontend projects so later phases have somewhere to add code.

- [X] T001 Add backend runtime dependencies (fastapi, uvicorn[standard], sqlmodel, alembic, psycopg2-binary) and dev dependencies (httpx) to `backend/pyproject.toml`, preserving the existing `scoring-engine` package config
- [X] T002 [P] Create `backend/docker-compose.yml` defining a `postgres:16` service for local dev/test (research.md #4)
- [X] T003 [P] Create `backend/.env.example` documenting `DATABASE_URL` and `TEST_DATABASE_URL` (no secrets committed)
- [X] T004 Initialize Alembic scaffolding in `backend/alembic/` (`alembic.ini`, `env.py` reading `DATABASE_URL` from environment) — depends on T001
- [X] T005 [P] Create backend source package skeleton: `backend/src/models/__init__.py`, `backend/src/services/__init__.py`, `backend/src/api/__init__.py`, `backend/src/api/routers/__init__.py` per plan.md Project Structure
- [X] T006 [P] Scaffold a Next.js App Router project (TypeScript + Tailwind CSS) in `frontend/` per plan.md Structure Decision
- [X] T007 Configure frontend testing tooling: Vitest + React Testing Library config (`frontend/vitest.config.ts`) and Playwright config (`frontend/playwright.config.ts`) per research.md #7 — depends on T006

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persistence layer, base models, and app skeletons that every user story builds on.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T008 Create `backend/src/db.py`: SQLModel engine + session factory reading `DATABASE_URL` from environment (research.md #3) — depends on T001
- [X] T009 [P] Create `Match` model + `MatchType`/`MatchStatus` enums in `backend/src/models/match.py` (data-model.md Entity: Match)
- [X] T010 [P] Create `Team` model + `TeamSide` enum in `backend/src/models/team.py` (data-model.md Entity: Team)
- [X] T011 [P] Create `Player` model in `backend/src/models/player.py` (data-model.md Entity: Player)
- [X] T012 [P] Create `Score` model in `backend/src/models/score.py` (data-model.md Entity: Score)
- [X] T013 [P] Create `ScoreEvent` and `AppliedUndoRequest` models in `backend/src/models/score_event.py` (data-model.md Entity: ScoreEvent; ADR-0002)
- [X] T014 Export all models from `backend/src/models/__init__.py` so their tables register on `SQLModel.metadata` — depends on T009, T010, T011, T012, T013
- [X] T015 Generate the initial Alembic migration creating all tables (match, team, player, score, score_event, applied_undo_request) in `backend/alembic/versions/` — depends on T004, T014
- [X] T016 Create the FastAPI app instance with CORS middleware in `backend/src/api/main.py` — depends on T005
- [X] T017 [P] Create the DB session dependency (`get_session`) in `backend/src/api/deps.py` — depends on T008
- [X] T018 [P] Create Pydantic request/response schemas mirroring `contracts/openapi.yaml` in `backend/src/api/schemas.py`
- [X] T019 [P] Create `backend/tests/integration/conftest.py`: real local Postgres fixture with per-test transaction rollback (research.md #4) — depends on T015, T017
- [X] T020 [P] Create `frontend/src/lib/api-client.ts`: typed fetch wrapper matching `contracts/openapi.yaml` — depends on T006
- [X] T021 [P] Create `frontend/src/app/layout.tsx`: root layout + global Tailwind styles — depends on T006

**Checkpoint**: Foundation ready — user story implementation can now begin.

---

## Phase 3: User Story 1 - Create a new match (Priority: P1) 🎯 MVP

**Goal**: An organizer can create a match (team names, 2 players/team, match type, tie-break
setting) and land on a screen showing the persisted, zeroed score state.

**Independent Test**: Submit the create-match form (or `POST /matches`) with valid data and
verify a `Match` row is persisted with the exact configuration entered, status `ONGOING`,
and an associated `Score` row initialized to zero.

### Tests for User Story 1 ⚠️ write first, confirm they fail, then implement

- [X] T022 [P] [US1] Contract test for `POST /matches` (201 success shape + 422 validation-error shape) in `backend/tests/contract/test_create_match_contract.py`
- [X] T023 [P] [US1] Integration test: creating a match persists Match + 2 Teams + 4 Players + a zero-initialized Score, status `ONGOING`, in `backend/tests/integration/test_create_match.py`
- [X] T024 [P] [US1] Integration test: a missing required field (any team/player name) is rejected with no partial Match/Team/Player rows persisted (FR-004) in `backend/tests/integration/test_create_match_validation.py`

### Implementation for User Story 1

- [X] T025 [US1] Implement `create_match(...)` in `backend/src/services/match_service.py`: validates required fields, creates Match + 2 Team rows (sides A/B) + 4 Player rows + a Score row initialized from `ScoringEngine(config).state`, all in one DB transaction — depends on T009–T014, T024
- [X] T026 [US1] Implement `get_match(match_id)` in `backend/src/services/match_service.py`: loads Match + Teams + Players + Score and serializes to the `MatchDetail` shape — depends on T025
- [X] T027 [US1] Implement `POST /matches` and `GET /matches/{matchId}` routes in `backend/src/api/routers/matches.py` returning 201/200/404/422 per `contracts/openapi.yaml` — depends on T025, T026, T018
- [X] T028 [US1] Register the matches router on the FastAPI app in `backend/src/api/main.py` — depends on T027, T016
- [X] T029 [P] [US1] Build `CreateMatchForm` (team names, 2 players/team, match type, tie-break toggle, client-side required-field validation) in `frontend/src/components/CreateMatchForm.tsx` — depends on T020
- [X] T030 [US1] Build the Create Match page wiring `CreateMatchForm` to `POST /matches` and redirecting to `/matches/{id}` on success in `frontend/src/app/matches/new/page.tsx` — depends on T029
- [X] T031 [US1] Build the Live Scoring page shell that fetches `GET /matches/{id}` on mount and displays the zeroed score state in `frontend/src/app/matches/[matchId]/page.tsx` — depends on T020, T027
- [X] T032 [P] [US1] Add a "Create New Match" entry point to the Home page in `frontend/src/app/page.tsx` — depends on T021

**Checkpoint**: User Story 1 is fully functional and independently testable.

---

## Phase 4: User Story 2 - Live Scoring screen and point recording (Priority: P1)

**Goal**: The organizer sees both teams' live points/games/sets and can tap "Point Team
A/B" to record a point, with the scoring-engine's calculated state persisted and displayed.

**Independent Test**: Create a match, award points via the UI/API, and verify the displayed
score matches the scoring-engine's state after each tap, including Deuce/Advantage/tie-break
displays.

### Tests for User Story 2 ⚠️ write first, confirm they fail, then implement

- [X] T033 [P] [US2] Contract test for `POST /matches/{matchId}/points` (200 success + 409 non-ongoing shape) in `backend/tests/contract/test_award_point_contract.py`
- [X] T034 [P] [US2] Integration test: awarding points progresses points/games/sets exactly per scoring-engine rules, including Deuce/Advantage display, in `backend/tests/integration/test_point_award.py`
- [X] T035 [P] [US2] Integration test: awarding points in tie-break mode returns numeric point display (not Love/15/30/40) in `backend/tests/integration/test_point_award_tie_break.py`
- [X] T036 [P] [US2] Integration test: point award is rejected with 409 against a match whose status is not `ONGOING` (FR-006) in `backend/tests/integration/test_point_award_status_guard.py`

### Implementation for User Story 2

- [X] T037 [US2] Implement `_load_engine_for_match(match_id)` in `backend/src/services/scoring_service.py`: reconstructs a `ScoringEngine` for a match from its `ScoreEvent` rows using each event's stored `resulting_*` snapshot (data-model.md "Rehydration") — depends on T013, T014
- [X] T038 [US2] Implement `award_point(match_id, team, client_request_id)` in `backend/src/services/scoring_service.py`: 409s if `Match.status != ONGOING`, returns the persisted result unchanged if `client_request_id` was already applied (ADR-0002), else calls `engine.award_point`, persists the new `ScoreEvent` and overwrites `Score` in one transaction — depends on T037, T036
- [X] T039 [US2] Implement `POST /matches/{matchId}/points` route in `backend/src/api/routers/matches.py` returning 200/409/422 per `contracts/openapi.yaml` — depends on T038
- [X] T040 [P] [US2] Build `LiveScoreboard` component displaying points/games/sets with Deuce/Advantage/tie-break-numeric display rules in `frontend/src/components/LiveScoreboard.tsx` — depends on T020
- [X] T041 [P] [US2] Build `ScoringControls` component with "Point Team A"/"Point Team B" buttons, generating one `client_request_id` per tap, in `frontend/src/components/ScoringControls.tsx` — depends on T020
- [X] T042 [US2] Wire `LiveScoreboard` + `ScoringControls` into the Live Scoring page, updating displayed state from each point response in `frontend/src/app/matches/[matchId]/page.tsx` — depends on T031, T040, T041, T039

**Checkpoint**: User Stories 1 AND 2 both work independently — live scoring is fully usable end to end.

---

## Phase 5: User Story 3 - Undo last point (Priority: P1)

**Goal**: The organizer can tap "Undo last point" to revert the most recent scoring action.

**Independent Test**: Award several points, tap undo, and verify the displayed state matches
the state before the last point was awarded.

### Tests for User Story 3 ⚠️ write first, confirm they fail, then implement

- [X] T043 [P] [US3] Contract test for `POST /matches/{matchId}/undo` in `backend/tests/contract/test_undo_contract.py`
- [X] T044 [P] [US3] Integration test: undo reverts to the exact prior state, including across game/set/tie-break boundaries, in `backend/tests/integration/test_undo.py`
- [X] T045 [P] [US3] Integration test: undo is a no-op when the event log is empty, and 409 when the match is not `ONGOING`, in `backend/tests/integration/test_undo_edge_cases.py`
- [X] T046 [P] [US3] Integration test: a retried undo with the same `client_request_id` does not double-undo (ADR-0002) in `backend/tests/integration/test_undo_idempotency.py`

### Implementation for User Story 3

- [X] T047 [US3] Implement `undo(match_id, client_request_id)` in `backend/src/services/scoring_service.py`: checks `AppliedUndoRequest` for an existing `client_request_id`, else deletes the last `ScoreEvent`, overwrites `Score` from the new-last event (or initial state), and records an `AppliedUndoRequest` — all in one transaction — depends on T037, T046
- [X] T048 [US3] Implement `POST /matches/{matchId}/undo` route in `backend/src/api/routers/matches.py` returning 200/409 per `contracts/openapi.yaml` — depends on T047
- [X] T049 [US3] Add an "Undo last point" control to `ScoringControls` — disabled when there are no recorded points — wired to `POST /matches/{matchId}/undo` in `frontend/src/components/ScoringControls.tsx` — depends on T041, T048

**Checkpoint**: User Stories 1, 2, AND 3 all work independently.

---

## Phase 6: User Story 4 - Resume live state after reload (Priority: P1)

**Goal**: Reloading the Live Scoring screen (or reopening a backgrounded app) restores the
exact current state from persistence rather than resetting.

**Independent Test**: Award points, reload against the persisted match, and verify the
reloaded screen shows identical score state — including correct tie-break restoration.

### Tests for User Story 4 ⚠️ write first, confirm they fail, then implement

- [X] T050 [P] [US4] Integration test: `GET /matches/{matchId}` after several point-award/undo calls returns state identical to what was last persisted (FR-007) in `backend/tests/integration/test_reload_state_restoration.py`
- [X] T051 [P] [US4] Integration test: `GET /matches/{matchId}` mid-tie-break restores `is_tie_break` and numeric point display correctly (not Love/15/30/40) in `backend/tests/integration/test_reload_tie_break_restoration.py`
- [X] T052 [P] [US4] Playwright e2e test: award points, hard-reload the Live Scoring page, and confirm identical displayed score, in `frontend/tests/e2e/reload-state.spec.ts` — depends on T042

### Implementation for User Story 4

- [X] T053 [US4] Ensure the Live Scoring page always re-fetches from `GET /matches/{matchId}` on mount/reload rather than relying on any client-cached state, in `frontend/src/app/matches/[matchId]/page.tsx` — depends on T042

**Checkpoint**: User Stories 1–4 all work independently; state is refresh-safe.

---

## Phase 7: User Story 5 - End match (Priority: P2)

**Goal**: The organizer can finalize a match once the scoring-engine reports a win, moving
it to history and disabling further scoring.

**Independent Test**: Complete a match to a winning condition, verify "End match" becomes
available, tap it, and verify status becomes `COMPLETED` with controls disabled.

### Tests for User Story 5 ⚠️ write first, confirm they fail, then implement

- [X] T054 [P] [US5] Contract test for `POST /matches/{matchId}/end` (200 success + 409 win-condition-not-met shape) in `backend/tests/contract/test_end_match_contract.py`
- [X] T055 [P] [US5] Integration test: `end_match` transitions status to `COMPLETED` only when the scoring-engine reports a win, and further point/undo calls then 409 in `backend/tests/integration/test_end_match.py`

### Implementation for User Story 5

- [X] T056 [US5] Implement `end_match(match_id)` in `backend/src/services/scoring_service.py`: 409s if `Match.status != ONGOING` or the current `ScoreState.status` is not `COMPLETED` per the engine, else sets `Match.status = COMPLETED` — depends on T037
- [X] T057 [US5] Implement `POST /matches/{matchId}/end` route in `backend/src/api/routers/matches.py` returning 200/409 per `contracts/openapi.yaml` — depends on T056
- [X] T058 [US5] Add an "End match" control to `ScoringControls`, enabled only when the fetched match state reports a win condition, disabling all scoring controls once completed, in `frontend/src/components/ScoringControls.tsx` — depends on T049, T057

**Checkpoint**: User Stories 1–5 all work independently.

---

## Phase 8: User Story 6 - Home screen match lists (Priority: P2)

**Goal**: The organizer can see separate lists of ongoing and past matches from the Home
screen and open either to view current or final scores.

**Independent Test**: Create two matches, complete one, and verify the Home screen correctly
lists one under "Ongoing" and one under "Past".

### Tests for User Story 6 ⚠️ write first, confirm they fail, then implement

- [X] T059 [P] [US6] Contract test for `GET /matches` (unfiltered and `status`-filtered) in `backend/tests/contract/test_list_matches_contract.py`
- [X] T060 [P] [US6] Integration test: ongoing and completed matches are correctly split into separate result sets in `backend/tests/integration/test_list_matches.py`

### Implementation for User Story 6

- [X] T061 [US6] Implement `list_matches(status_filter)` in `backend/src/services/match_service.py`, ordered by `created_at` descending — depends on T025
- [X] T062 [US6] Implement `GET /matches` route in `backend/src/api/routers/matches.py` per `contracts/openapi.yaml` — depends on T061
- [X] T063 [P] [US6] Build `MatchList` component rendering match summaries linking to `/matches/{id}` in `frontend/src/components/MatchList.tsx` — depends on T020
- [X] T064 [US6] Wire the Home page to fetch `GET /matches?status=ONGOING` and `GET /matches?status=COMPLETED` into "Ongoing Matches" and "Past Matches" sections in `frontend/src/app/page.tsx` — depends on T032, T062, T063

**Checkpoint**: User Stories 1–6 all work independently.

---

## Phase 9: User Story 7 - Pause and resume match (Priority: P3)

**Goal**: The organizer can pause an ongoing match without ending it, and resume later.

**Independent Test**: Pause an ongoing match, verify point buttons are disabled while
paused, then resume and verify point buttons re-enable and prior state is unchanged.

### Tests for User Story 7 ⚠️ write first, confirm they fail, then implement

- [X] T065 [P] [US7] Contract test for `POST /matches/{matchId}/pause` and `/resume` in `backend/tests/contract/test_pause_resume_contract.py`
- [X] T066 [P] [US7] Integration test: pause disables scoring and preserves score state; resume restores `ONGOING` without altering score in `backend/tests/integration/test_pause_resume.py`
- [X] T067 [P] [US7] Integration test: point/undo requests against a `PAUSED` match are rejected with 409 (FR-006, FR-011) in `backend/tests/integration/test_pause_scoring_guard.py`

### Implementation for User Story 7

- [X] T068 [US7] Implement `pause_match(match_id)` and `resume_match(match_id)` in `backend/src/services/scoring_service.py`: status-only transitions with 409 guards, no `Score` mutation — depends on T037
- [X] T069 [US7] Implement `POST /matches/{matchId}/pause` and `/resume` routes in `backend/src/api/routers/matches.py` — depends on T068
- [X] T070 [P] [US7] Build `PausedBanner` component ("Match Paused" indicator) in `frontend/src/components/PausedBanner.tsx` — depends on T020
- [X] T071 [US7] Add "Pause match"/"Resume" controls to `ScoringControls` and show `PausedBanner` on the Live Scoring page when status is `PAUSED` — depends on T058, T069, T070
- [X] T072 [US7] Label paused matches distinctly as "Paused" in the Home screen's Ongoing Matches list in `frontend/src/components/MatchList.tsx` — depends on T063, T069

**Checkpoint**: All 7 user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature verification once every user story is implemented.

- [X] T073 [P] Playwright e2e test covering the full match lifecycle (create → score → deuce → tie-break → pause/resume → undo → end), mirroring quickstart.md, in `frontend/tests/e2e/match-lifecycle.spec.ts`
- [X] T074 [P] Manual/Playwright viewport check confirming the Live Scoring screen is usable at mobile widths and records a point in ≤2 taps (FR-010, Constitution Principle V)
- [X] T075 [P] Code-review pass confirming zero scoring arithmetic exists outside `backend/src/scoring_engine/` (SC-004) — every mutation in `scoring_service.py` calls into the engine rather than computing points/games/sets itself
- [X] T076 Run the full `quickstart.md` golden-path and edge-case checklist against the deployed-locally stack and record results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Stories (Phase 3–9)**: All depend on Foundational completion
  - US1 (P1) has no dependency on other stories — it is the MVP
  - US2, US3 (P1) depend on US1 existing (need a match + `GET /matches/{id}` to display against) but are independently testable once US1 is in place
  - US4 (P1) depends on US2/US3 existing (there must be scoring actions to reload state after) but adds no new endpoint
  - US5 (P2) depends on US2 (`_load_engine_for_match`) but is independently testable
  - US6 (P2) depends on US1 (`create_match`) but touches no scoring logic
  - US7 (P3) depends on US2's rehydration helper but is independently testable
- **Polish (Phase 10)**: Depends on all desired user stories being complete

### Within Each User Story

- Tests MUST be written and FAIL before implementation (Constitution Principle I)
- Models (Foundational) → services → API routes → frontend components → page wiring
- Story complete and checkpointed before moving to the next priority

### Parallel Opportunities

- Setup: T002, T003, T005, T006 in parallel; T007 after T006
- Foundational: T009–T013 (all model files) in parallel; T017, T018, T019, T020, T021 in parallel once their individual dependencies are met
- All `[P]`-marked tests within a story phase can run in parallel (different files)
- Different user stories can be staffed in parallel once Phase 2 is complete, respecting the light cross-story dependencies noted above

---

## Parallel Example: User Story 2

```bash
# Launch all tests for User Story 2 together:
Task: "Contract test for POST /matches/{matchId}/points in backend/tests/contract/test_award_point_contract.py"
Task: "Integration test for point progression in backend/tests/integration/test_point_award.py"
Task: "Integration test for tie-break numeric display in backend/tests/integration/test_point_award_tie_break.py"
Task: "Integration test for 409 status guard in backend/tests/integration/test_point_award_status_guard.py"

# Launch independent frontend components for User Story 2 together:
Task: "Build LiveScoreboard component in frontend/src/components/LiveScoreboard.tsx"
Task: "Build ScoringControls component in frontend/src/components/ScoringControls.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Create a match via the UI, confirm persisted state and zeroed Score
5. Demo if ready — note this MVP has no scoring interaction yet (that's US2)

### Incremental Delivery (recommended order — matches spec.md priorities)

1. Setup + Foundational → foundation ready
2. US1 (Create match) → validate independently
3. US2 (Live scoring/point recording) → validate independently → this is the first genuinely usable increment
4. US3 (Undo) → validate independently
5. US4 (Reload resilience) → validate independently
6. US5 (End match) → validate independently
7. US6 (Home screen lists) → validate independently
8. US7 (Pause/resume) → validate independently
9. Phase 10 (Polish) → full quickstart.md pass

### Parallel Team Strategy

With multiple developers, after Foundational is done:

- Developer A: US1 → US2 → US3 (the core live-scoring path, sequential due to light dependencies)
- Developer B: US6 (Home screen lists) — only needs `create_match`/`list_matches` from US1
- Developer C: US5, US7 (end/pause/resume) — can start once US2's rehydration helper (`_load_engine_for_match`, T037) lands

---

## Notes

- `[P]` tasks = different files, no unresolved dependency
- `[Story]` label maps every user-story-phase task to its story for traceability
- Every mutating service function goes through `_load_engine_for_match` (T037) and the
  scoring-engine's `award_point`/`undo` — never through direct arithmetic on `Score` fields
  (Constitution Principle II, FR-005)
- Commit after each task or logical group
- Stop at any checkpoint to validate a story independently before continuing
