# Tasks: Spectator Viewing, Singles Match Support & Final Score Breakdown

**Input**: Design documents from `/specs/003-spectator-singles-scores/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/openapi.yaml, quickstart.md

**Tests**: REQUIRED for this feature (not optional). Constitution Principle I mandates TDD for
scoring-domain logic — `set_history.py`'s set-breakdown derivation qualifies even though it's
read-only. Principle VI mandates a contract test for every changed API contract and an
integration test for behavior crossing the scoring-engine boundary. Every test below MUST be
written and MUST fail before its corresponding implementation task (Red-Green-Refactor).

**Organization**: Tasks are grouped by user story (spec.md priorities P1–P3). Unlike
002-match-management, all three stories here are **mutually independent** — none requires
another story's new work to exist (each only depends on the already-completed
002-match-management baseline). Any of the three could ship alone, in any order.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no unresolved dependency)
- **[Story]**: Which user story this task belongs to (US1–US3)
- File paths are exact and relative to the repository root

## Path Conventions (Web application — unchanged from 002)

- Backend: `backend/src/{scoring_engine,services,api}/`, `backend/tests/{unit,contract,integration}/`
- Frontend: `frontend/src/{app,components,lib}/`, `frontend/tests/{unit,e2e}/`

---

## Phase 1: Setup — not required

This feature introduces zero new dependencies, zero new tables/migrations, and zero new
tooling (plan.md Summary). All project setup, dependency, and infrastructure work is already
in place from 002-match-management. Proceed directly to Phase 3.

## Phase 2: Foundational — not required

No shared prerequisite blocks more than one user story here. Each story below touches its own
new files; where two stories edit the same existing file (`LiveScoreboard.tsx`), each edit is
additive and independently shippable (research.md #2, #4) — there is nothing that must be
built once "for everyone" before story work can start. Proceed directly to Phase 3.

---

## Phase 3: User Story 1 - Spectator live view (Priority: P1) 🎯 MVP of this feature

**Goal**: Anyone with a match's link can open a read-only view that shows the current score and
updates automatically as the organizer scores, pauses, resumes, or ends the match.

**Independent Test**: From an organizer's device, create a match (any existing 002 doubles
match works — no dependency on US2/US3) and score it. From a second browser
session/incognito window, open the match's spectator link and confirm no scoring controls are
present, the score matches, and it updates within a few seconds of each organizer action
without the spectator reloading.

### Tests for User Story 1 ⚠️ write first, confirm they fail, then implement

- [x] T001 [P] [US1] Playwright e2e test using two browser contexts (organizer + spectator):
      organizer creates and scores a match while a spectator's already-open
      `/matches/{id}/watch` tab reflects each point, pause, resume, and match-end without
      reloading; also verify no scoring controls render at any status, in
      `frontend/tests/e2e/spectator-view.spec.ts`
- [x] T002 [P] [US1] Vitest + React Testing Library test asserting the spectator page never
      renders a "Point Team A/B", "Undo", "Pause"/"Resume", or "End match" control, for
      ONGOING/PAUSED/COMPLETED match fixtures, in `frontend/tests/unit/SpectatorPage.test.tsx`
- [x] T003 [P] [US1] Vitest test: opening the spectator route for a nonexistent match id shows
      a "Match not found" message (reusing the existing 404 handling pattern from
      `frontend/src/app/matches/[matchId]/page.tsx`), in
      `frontend/tests/unit/SpectatorPage.test.tsx`

### Implementation for User Story 1

- [x] T004 [US1] Build the spectator route in
      `frontend/src/app/matches/[matchId]/watch/page.tsx`: fetches `GET /matches/{matchId}` via
      the existing `getMatch()` from `api-client.ts` on mount, polls every ~3s with
      `setInterval` (research.md #1), renders `LiveScoreboard` + `PausedBanner` (when PAUSED),
      shows a "Match not found" message on 404, and imports no mutating api-client function
      (`awardPoint`/`undoLastPoint`/`pauseMatch`/`resumeMatch`/`endMatch`) at all
      (research.md #2) — depends on T001, T002, T003 (failing tests exist)
- [x] T005 [P] [US1] Build `CopySpectatorLinkButton` (copies
      `${window.location.origin}/matches/{id}/watch` via the Clipboard API, with a brief
      copied-confirmation state) in `frontend/src/components/CopySpectatorLinkButton.tsx`
- [x] T006 [US1] Wire `CopySpectatorLinkButton` into the organizer's Live Scoring page header in
      `frontend/src/app/matches/[matchId]/page.tsx` (FR-006) — depends on T005

**Checkpoint**: User Story 1 is fully functional and independently testable — spectators can
watch any existing match live, with zero backend changes required.

---

## Phase 4: User Story 2 - Singles (1v1) match support (Priority: P2)

**Goal**: An organizer can create a match with 1 player per team (singles) instead of 2
(doubles), and every display that shows player names reflects the right count.

**Independent Test**: Create a match choosing "Singles" with 1 player name per team; verify it
persists with exactly 1 `Player` row per `Team`, and that the Live Scoring page and spectator
view (US1's route, if built — otherwise the organizer's page alone suffices for this story's
own independent test) show exactly that 1 name per team, no blank second slot.

### Tests for User Story 2 ⚠️ write first, confirm they fail, then implement

- [x] T007 [P] [US2] Contract test: `POST /matches` accepts `team_a_players`/`team_b_players`
      of length 1 (singles) and of length 2 (doubles), and rejects a request where the two
      arrays have different lengths with 422, in
      `backend/tests/contract/test_create_match_singles_contract.py`
- [x] T008 [P] [US2] Integration test: creating a singles match persists exactly 1 `Player` row
      per `Team` (2 total) with the correct names, status `ONGOING`, zeroed `Score`, in
      `backend/tests/integration/test_create_singles_match.py`
- [x] T009 [P] [US2] Integration test: `GET /matches/{id}` and `GET /matches` responses for a
      singles match return exactly 1 player name per team (never a blank/placeholder second
      slot), and a doubles match created in the same test run still returns 2, in
      `backend/tests/integration/test_singles_display_everywhere.py`

### Implementation for User Story 2

- [x] T010 [US2] Relax `team_a_players`/`team_b_players` on `CreateMatchRequest` and
      `MatchDetail` from `min_length=2, max_length=2` to `min_length=1, max_length=2`, and add
      a model validator rejecting requests where the two arrays' lengths differ, in
      `backend/src/api/schemas.py` — depends on T007
- [x] T011 [US2] Confirm/adjust `match_service.create_match`'s required-field validation for
      the relaxed 1-or-2 cardinality (existing logic already generalizes via `enumerate` over
      whatever length is submitted — verify no hardcoded "2" remains) in
      `backend/src/services/match_service.py` — depends on T008, T009, T010
- [x] T012 [P] [US2] Add a Singles/Doubles selector to `CreateMatchForm` that toggles rendering
      1 vs. 2 player-name inputs per team and submits the correspondingly-sized arrays, in
      `frontend/src/components/CreateMatchForm.tsx`
- [x] T013 [P] [US2] Relax `team_a_players`/`team_b_players` types from the fixed
      `[string, string]` tuple to `string[]` on `CreateMatchRequest` and `MatchDetail`, in
      `frontend/src/lib/api-client.ts`
- [x] T014 [US2] Relax `LiveScoreboard`'s `players` prop type from `[string, string]` to
      `string[]` (the existing `.join(" / ")` rendering already handles any length correctly)
      in `frontend/src/components/LiveScoreboard.tsx` — depends on T013

**Checkpoint**: User Story 2 is fully functional and independently testable — singles matches
can be created, scored, and correctly displayed end-to-end; doubles behavior is unchanged.

---

## Phase 5: User Story 3 - Final score breakdown on match end (Priority: P3)

**Goal**: Once a match is completed, the full set-by-set score (e.g., "6-4, 7-6(5)") is shown,
not just the winner.

**Independent Test**: Play any match (singles or doubles — independent of US2) to completion
across multiple sets including one tie-break-decided set, end it, and verify the Live Scoring
page immediately shows the correct full breakdown with the tie-break set visibly distinguished;
reopening the match later (or via US1's spectator view, if built) shows the same breakdown.

### Tests for User Story 3 ⚠️ write first, confirm they fail, then implement

- [x] T015 [P] [US3] Unit tests for `derive_set_scores` covering: straight sets with no
      tie-break, a tie-break-decided set (asserting the "7-6(5)"-style
      `games_a/games_b/tie_break_loser_points` values per research.md #4), a match with an
      in-progress trailing set that must be excluded from the result, and singles/doubles
      indifference (the function only ever sees `ScoreEvent`/`ScoreState`, never player
      counts), in `backend/tests/unit/test_set_history.py`
- [x] T016 [P] [US3] Integration test: driving a real match through point-award/undo calls to
      completion (including one tie-break set) against real Postgres, then asserting
      `GET /matches/{id}`'s `set_scores` matches the actual sets played, and that
      `set_scores` is empty for ONGOING/PAUSED matches, in
      `backend/tests/integration/test_final_score_breakdown.py`

### Implementation for User Story 3

- [x] T017 [US3] Implement `derive_set_scores(events: list[EngineScoreEvent]) -> list[SetScore]`
      in new file `backend/src/scoring_engine/set_history.py` per research.md #4 (walks
      consecutive event snapshots, detects `sets_a`/`sets_b` increments, reconstructs the
      just-finished set's game score from the *previous* event plus the triggering team's +1,
      and applies the 7-6(N) tie-break display convention when the previous event's
      `resulting_is_tie_break` was `True`) — depends on T015
- [x] T018 [US3] Add a `SetScore` schema (`games_a`, `games_b`, `tie_break_loser_points: int |
      None`) and a `set_scores: list[SetScore]` field on `MatchDetail` in
      `backend/src/api/schemas.py` — depends on T017
- [x] T019 [US3] In `match_service.serialize_match_detail`, when `match.status == COMPLETED`,
      load the match's `ScoreEvent` rows ordered by `sequence` and call `derive_set_scores`,
      attaching the result as `set_scores`; return an empty list for ONGOING/PAUSED matches, in
      `backend/src/services/match_service.py` — depends on T016, T017, T018
- [x] T020 [P] [US3] Add a `SetScore` type and `set_scores: SetScore[]` field to `MatchDetail`
      in `frontend/src/lib/api-client.ts` — depends on T018
- [x] T021 [US3] Render the final score breakdown (e.g., "6-4, 7-6(5)") in `LiveScoreboard` when
      `match.set_scores` is non-empty, alongside the existing winner indication, in
      `frontend/src/components/LiveScoreboard.tsx` — depends on T020

**Checkpoint**: User Story 3 is fully functional and independently testable — the breakdown
appears immediately on match end and on every subsequent reload/spectator view, for both
singles and doubles matches, with zero new persisted data.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature verification once all three stories are implemented.

- [x] T022 [P] Playwright/manual viewport check confirming the spectator view renders
      correctly and legibly at mobile widths (Constitution Principle V) — re-run
      `spectator-view.spec.ts` on the `mobile-chrome` Playwright project alongside `chromium`
- [x] T023 [P] Code-review pass confirming `set_history.py` performs no new scoring
      arithmetic — it only reads already-computed `ScoreEvent.resulting_*` snapshots — and
      that this feature introduced zero new Alembic migrations and zero new backend routes,
      matching plan.md's Summary claim
- [x] T024 Run the full `quickstart.md` golden-path checklist (all 4 sections: singles
      creation/display, spectator live view, final score breakdown, automated verification)
      against the locally-running stack and record results

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup / Foundational (Phases 1–2)**: Not required — see notes above
- **User Stories (Phase 3–5)**: Each depends only on the already-completed
  002-match-management baseline, not on each other. US1, US2, and US3 can be implemented,
  tested, and shipped in any order, or in parallel by different developers.
- **Polish (Phase 6)**: Depends on all three stories being complete (T022 specifically
  exercises US1's spectator route; T023 exercises US3's `set_history.py`; T024 exercises all
  three).

### Within Each User Story

- Tests MUST be written and FAIL before implementation (Constitution Principle I)
- Backend schema/service changes before frontend changes that consume them (US2, US3)
- Story complete and checkpointed before moving to the next priority (if working serially)

### Parallel Opportunities

- All three user-story phases (3, 4, 5) can be staffed in parallel once this plan is approved
  — there is no cross-story blocking dependency, unlike 002.
- Within US1: T001, T002, T003 (all tests, different files) in parallel; T005 in parallel with
  T004.
- Within US2: T007, T008, T009 (all tests) in parallel; T012, T013 in parallel with each other
  and with the backend tasks (T010, T011).
- Within US3: T015, T016 (tests) in parallel; T020 in parallel with T017/T018 (different
  files), though T021 depends on T020.
- Note: US2's T014 and US3's T021 both edit `LiveScoreboard.tsx` — if staffed in parallel by
  different people, sequence these two specific edits to avoid a merge conflict (both are
  small, additive changes to the same file; not a design dependency).

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Playwright e2e test for spectator live sync in frontend/tests/e2e/spectator-view.spec.ts"
Task: "Vitest test: spectator page renders no scoring controls in frontend/tests/unit/SpectatorPage.test.tsx"
Task: "Vitest test: spectator page 404 handling in frontend/tests/unit/SpectatorPage.test.tsx"

# Launch independent frontend pieces together:
Task: "Build CopySpectatorLinkButton in frontend/src/components/CopySpectatorLinkButton.tsx"
```

---

## Implementation Strategy

### Suggested order (by priority, matching spec.md)

1. US1 (Spectator live view) — the headline new capability; ships with zero backend changes.
2. US2 (Singles match support) — independent; can be done before, after, or alongside US1.
3. US3 (Final score breakdown) — independent; can be done before, after, or alongside US1/US2.
4. Phase 6 (Polish) — full quickstart.md pass once all three are in.

### Parallel Team Strategy

With multiple developers, after confirming this plan:

- Developer A: US1 (spectator route + copy-link button) — entirely frontend, zero backend
  dependency.
- Developer B: US2 (singles support) — backend schema/validation, then `CreateMatchForm`.
- Developer C: US3 (final score breakdown) — `set_history.py` + integration first (TDD), then
  the `MatchDetail`/`LiveScoreboard` plumbing.

Only coordination point: US2's and US3's edits to `LiveScoreboard.tsx` (T014, T021) — small,
additive, sequence to avoid a merge conflict.

---

## Notes

- `[P]` tasks = different files, no unresolved dependency
- `[Story]` label maps every user-story-phase task to its story for traceability
- This feature adds zero Alembic migrations and zero new backend routes — confirmed in
  plan.md's Constitution Check and re-confirmed by T023
- Commit after each task or logical group
- Stop at any checkpoint to validate a story independently before continuing
