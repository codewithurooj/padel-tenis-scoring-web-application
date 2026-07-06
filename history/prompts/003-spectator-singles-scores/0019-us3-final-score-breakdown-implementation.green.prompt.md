---
id: 0019
title: US3 final score breakdown implementation
stage: green
date: 2026-07-05
surface: agent
model: claude-sonnet-5
feature: 003-spectator-singles-scores
branch: 003-spectator-singles-scores
user: codewithurooj
command: continue implementation of spec 3
labels: ["set-history", "final-score-breakdown", "us3", "tdd-green"]
links:
  spec: specs/003-spectator-singles-scores/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - backend/tests/unit/test_set_history.py
  - backend/tests/integration/test_final_score_breakdown.py
  - backend/src/scoring_engine/set_history.py
  - backend/src/api/schemas.py
  - backend/src/services/match_service.py
  - frontend/src/lib/api-client.ts
  - frontend/src/components/LiveScoreboard.tsx
  - frontend/tests/unit/SpectatorPage.test.tsx
  - frontend/tests/e2e/final-score-breakdown.spec.ts
  - specs/003-spectator-singles-scores/tasks.md
tests:
  - backend/tests/unit/test_set_history.py (5 tests, red then green)
  - backend/tests/integration/test_final_score_breakdown.py (2 tests, red then green)
  - frontend/tests/e2e/final-score-breakdown.spec.ts (1 test, new, mirrors quickstart.md
    section 3 since T021 had no dedicated frontend test in tasks.md's required list)
  - backend full pytest suite (88 tests, regression, passing)
  - frontend full e2e suite (7 tests, regression, passing)
---

## Prompt

continue implementation of spec 3

## Response snapshot

Implemented US3 (final score breakdown, T015-T021), the last of the three independent user
stories, following the same TDD red-green cycle.

Wrote T015 first: unit tests for `derive_set_scores` that drive a *real* `ScoringEngine`
through point sequences (never hand-crafted `ScoreEvent` snapshots) covering straight sets
(6-4, 6-3), a tie-break-decided set (alternating to 6-6, then 7-5 in the tie-break, asserting
`SetScore(games_a=7, games_b=6, tie_break_loser_points=5)`), an in-progress trailing set
correctly excluded, an empty-events edge case, and a structural note on singles/doubles
indifference (the function only ever touches `ScoreState`, mirroring FR-016's precedent in
`test_scoring_engine.py`). Confirmed red (`ModuleNotFoundError`), then implemented T017:
`backend/src/scoring_engine/set_history.py` — a pure, stdlib-only module (no DB/framework
import) with a `SetScore` frozen dataclass and `derive_set_scores`, walking events and
reconstructing each just-finished set's game score from the *previous* event's snapshot per
research.md #4's algorithm.

Wrote T016 next: an integration test against real Postgres driving a `BEST_OF_1` match through
a full 6-6-then-tie-break sequence via `award_point`/`end_match`, asserting `GET
/matches/{id}`'s `set_scores` matches, and that it's empty for ONGOING/PAUSED. Confirmed red
(`KeyError: 'set_scores'`), then implemented T018 (`SetScoreSchema` + `set_scores` field on
`MatchDetail` in `schemas.py`) and T019 (`serialize_match_detail` loads `ScoreEvent` rows and
calls `derive_set_scores` only when `match.status == COMPLETED`, else `[]`).

Then T020 (frontend `SetScore` type + `set_scores` field on `MatchDetail`) and T021 (render the
breakdown in `LiveScoreboard` via a new `formatSetScore` helper — noticed during implementation
that the "(N)" tie-break annotation must attach to whichever side actually has 6 games, not
always `games_b`, since either team can lose the tie-break; fixed before it became a display
bug). Added a new e2e test (`final-score-breakdown.spec.ts`, not in tasks.md's required test
list, same rationale as US2's `singles-match.spec.ts`) driving a real two-set match to
completion and asserting the identical breakdown text on both the organizer's page and the
spectator view.

Hit the *same* stale-backend-process issue as US2's checkpoint (flagged as a next-experiment
item there): the backend was still running without `--reload` from the US2 restart, so T018/
T019's schema and service changes weren't live, causing a `Cannot read properties of undefined
(reading 'length')` runtime error in the browser (`match.set_scores` was `undefined`). Killed
the stale process by PID via PowerShell and relaunched with `--reload` this time, which should
prevent a third recurrence for any remaining polish work.

Also saw one flaky full-suite run (`match-lifecycle.spec.ts` games-a stuck under 6 parallel
Playwright workers hammering the same Postgres instance) — confirmed via workers=1 and
workers=2 reruns that this was parallel-worker contention, not a regression; all 7 e2e tests
and all 88 backend tests pass cleanly at reduced concurrency.

## Outcome

- ✅ Impact: User Story 3 (final score breakdown) is fully implemented — completed matches now
  show the full set-by-set score (e.g., "6-4, 7-6(5)") on both the organizer's Live Scoring
  page and the spectator view, derived on read from the existing event log with zero new
  persisted data and zero new scoring arithmetic (the engine itself was not modified). All
  three user stories of 003-spectator-singles-scores are now complete.
- 🧪 Tests: 7 new backend tests green (5 unit + 2 integration), 1 new e2e test green; full
  88-test backend suite and full 7-test e2e suite confirmed non-regressed (at workers=2; a
  workers=6 run showed one contention-flake, not a real failure).
- 📁 Files: 1 new pure engine module, 1 schema addition, 1 service change, 2 frontend type/
  render changes, 2 new backend test files, 1 new e2e test file, tasks.md checkboxes updated.
- 🔁 Next prompts: Phase 6 Polish (T022-T024) — mobile-viewport re-run of
  `spectator-view.spec.ts`, a code-review pass confirming `set_history.py` does no new scoring
  arithmetic and zero new migrations/routes were introduced, and the full quickstart.md
  golden-path pass.
- 🧠 Reflection: the stale-backend-process issue recurred despite being flagged last
  checkpoint — worth treating "restart backend with --reload" as a standing first step at the
  start of any US3+ work in this session, not just a reactive fix. The tie-break annotation
  placement bug (assuming the loser is always `games_b`) is a good example of why driving the
  *actual* rendered UI in a browser (not just unit-testing the pure derivation function) caught
  something a backend-only test suite would have missed.

## Evaluation notes (flywheel)

- Failure modes observed: one repeat platform/process-management issue (stale backend without
  `--reload`, same class as US2's), one real display-logic bug caught before shipping (tie-break
  loser side assumed fixed), one confirmed-non-issue (parallel test-worker flake).
- Graders run and results (PASS/FAIL): TDD red-step check — PASS (both new test files
  confirmed failing for the right reason); green-step full regression sweep — PASS at reduced
  worker concurrency.
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): start backend dev servers with `--reload` by
  default for the remainder of this session to eliminate the recurring stale-process class of
  issue entirely.
