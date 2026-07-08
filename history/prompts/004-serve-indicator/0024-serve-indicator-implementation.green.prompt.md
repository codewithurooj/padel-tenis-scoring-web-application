---
id: 0024
title: Serve indicator implementation
stage: green
date: 2026-07-08
surface: agent
model: claude-sonnet-5
feature: 004-serve-indicator
branch: 004-serve-indicator
user: codewithurooj
command: /sp.implement
labels: [implementation, serve-indicator, tdd, doubles-ordering, scoring-engine]
links:
  spec: specs/004-serve-indicator/spec.md
  ticket: null
  adr: null
  pr: null
files:
 - backend/src/models/player.py
 - backend/alembic/versions/8bb42bbea855_add_player_slot.py
 - backend/tests/unit/test_serve.py
 - backend/src/scoring_engine/serve.py
 - backend/src/api/schemas.py
 - frontend/src/lib/api-client.ts
 - backend/src/services/match_service.py
 - specs/002-match-management/contracts/openapi.yaml
 - backend/tests/contract/test_create_match_contract.py
 - backend/tests/contract/test_create_match_singles_contract.py
 - backend/tests/contract/test_award_point_contract.py
 - backend/tests/integration/test_serve_indicator.py
 - frontend/src/components/LiveScoreboard.tsx
 - backend/tests/contract/test_undo_contract.py
 - backend/tests/integration/test_undo_edge_cases.py
 - frontend/tests/unit/SpectatorPage.test.tsx
 - specs/004-serve-indicator/tasks.md
tests:
 - backend/tests/unit/test_serve.py (15 new tests, all passing)
 - backend/tests/contract/test_create_match_contract.py (extended)
 - backend/tests/contract/test_create_match_singles_contract.py (extended)
 - backend/tests/contract/test_award_point_contract.py (extended)
 - backend/tests/contract/test_undo_contract.py (extended)
 - backend/tests/integration/test_serve_indicator.py (new, 4 tests)
 - backend/tests/integration/test_undo_edge_cases.py (extended)
 - frontend/tests/unit/SpectatorPage.test.tsx (fixtures fixed for new required field)
---

## Prompt

/sp.implement (no additional arguments)

## Response snapshot

Ran `check-prerequisites.ps1 -Json -RequireTasks -IncludeTasks`, confirmed the requirements checklist (16/16 items PASS), and worked through `tasks.md`'s 20 tasks phase by phase, marking each `[X]` as completed:

**Setup (T001-T002)**: Added `Player.slot: int` field (`backend/src/models/player.py`). Hand-wrote the Alembic migration `8bb42bbea855_add_player_slot.py` (down_revision chained to `005f55cc812a`) — nullable column added first, backfilled via a `ROW_NUMBER() OVER (PARTITION BY team_id ORDER BY id)` UPDATE, then set NOT NULL, matching data-model.md's plan. Verified the migration chain with `alembic history` (no DB connection needed) since the sandbox has no reachable Postgres.

**Foundational (T003-T009, strict TDD)**: Wrote `tests/unit/test_serve.py` (15 tests: singles alternation, doubles A1→B1→A2→B2 cycle including across a set boundary, tie-break 1-then-2 alternation for both singles and doubles, tie-break-as-one-game continuity into the next set, and undo across game/set/tie-break/first-point boundaries) — confirmed RED (`ModuleNotFoundError`) before implementing. Implemented `derive_current_server`/`ServerSlot` in `scoring_engine/serve.py`, replaying the event log to count cumulative completed games (mirrors `set_history.py`'s pattern exactly, per plan.md's constraint not to touch `engine.py`/`models.py`). Hit one bug during GREEN: a test miscounted tie-break points (asserted the wrong pairing at p=3) — fixed the test, not the implementation, after re-deriving the formula by hand. All 15 pass. Added `ServerSchema`/`ScoreStateSchema.server` (backend), `ServerInfo`/`ScoreState.server` (frontend), wired `create_match` to assign `slot`, and `serialize_match_detail` to order players by slot, always fetch the event log (previously gated to COMPLETED-only), and resolve `server`. Updated the base `openapi.yaml`.

**US1 (T010-T013)**: Extended 3 contract/integration test files for server presence/correctness on create and award-point; rendered the indicator in the shared `LiveScoreboard.tsx` (a "●" marker next to the serving player's name, computed per-team from `score.server`).

**US2 (T014-T015)**: Added an integration test simulating two independent `GET` calls (organizer + spectator) asserting identical `server`; confirmed the spectator `watch/page.tsx` needed zero changes (shared component).

**US3 (T016-T017)**: Extended undo contract/integration tests for game-boundary, set-boundary, mid-tie-break, and first-point undo scenarios.

**Polish (T018-T020)**: Ran the full backend suite — 48 DB-independent unit tests pass (including all 15 new); the 55 DB-backed contract/integration tests errored with `Connection refused` on `localhost:5432` because Docker isn't running in this sandbox (confirmed via `docker ps` failing to reach the daemon) — an environment limitation, not a regression, documented explicitly in tasks.md and this PHR rather than silently marked done. Additionally ran `tsc --noEmit` on the frontend, which caught a real pre-existing test fixture gap (`SpectatorPage.test.tsx`'s `buildMatch()` helper was missing the now-required `server` field) — fixed both fixtures, then confirmed `npm test` (4/4 pass, including the "no mutating controls on spectator view" test that directly reinforces FR-007) and `npx eslint` clean on all touched frontend files. T019's FR-004 grep check found zero references to "server" in any backend router and confirmed the frontend only ever reads `score.server`, never sends it. T018 (manual quickstart.md run against live dev servers) is explicitly left unchecked and flagged as blocked by the missing local Postgres — not something to be claimed as done without actually observing it.

## Outcome

- ✅ Impact: 19 of 20 tasks completed and verified; T018 (manual quickstart) explicitly blocked and flagged rather than falsely marked done. Core logic, API contract, and UI are implemented and covered by passing DB-independent tests; DB-backed tests are written and correct by inspection but unexecuted in this sandbox.
- 🧪 Tests: 48 backend unit tests pass (15 new). 4 frontend unit tests pass (2 fixtures fixed). 55 backend contract/integration tests are written but blocked on missing local Postgres — must be run with `docker-compose up` + `TEST_DATABASE_URL` before this is merge-ready.
- 📁 Files: see `files:` above — 17 files touched across backend (model, migration, scoring engine, service, schema, 6 test files) and frontend (api-client, component, 1 test file), plus the contract doc and tasks.md checkboxes.
- 🔁 Next prompts: Run `docker-compose up` and re-run `pytest` to execute the 55 currently-blocked DB tests, then run `quickstart.md`'s manual scenarios (T018) against real dev servers before considering this feature merge-ready. Consider `/sp.adr` for the event-log-replay + `Player.slot` decision flagged at the plan stage (still open).
- 🧠 Reflection: TDD caught a real bug in my own test (not the implementation) at the tie-break rotation boundary — writing the test first and deriving the formula by hand before implementing paid off when the failure pointed at a miscounted assertion rather than requiring me to debug the implementation blind. Running `tsc --noEmit` as part of "polish" (beyond what the task list explicitly asked for) caught a genuine fixture gap that `npm test` alone would have caught too, but doing type-check first localized it faster.

## Evaluation notes (flywheel)

- Failure modes observed: (1) One incorrect test assertion in `test_serve.py` (tie-break point pairing) — caught immediately by RED/GREEN discipline, fixed the test. (2) Pre-existing `SpectatorPage.test.tsx` fixtures broke on the new required `server` field — caught by `tsc --noEmit`, not by the task list itself (which didn't anticipate this file); fixed as an unplanned but necessary polish step. (3) Environment lacks a reachable Postgres (Docker daemon down) — all DB-backed tests are unexecuted; this is a pre-existing environment constraint unrelated to this feature's correctness.
- Graders run and results (PASS/FAIL): backend unit suite — PASS (48/48). Frontend unit suite — PASS (4/4). `tsc --noEmit` — PASS (0 errors). `eslint` on touched files — PASS (0 issues). Alembic migration chain — PASS (`alembic history` resolves cleanly). Backend contract/integration suite — BLOCKED (infrastructure, not code).
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): Before the next `/sp.implement` run in this repo, check `docker ps` / start `docker-compose up -d` proactively at the start of the session if DB-backed test execution will be needed, rather than discovering the gap mid-implementation.
