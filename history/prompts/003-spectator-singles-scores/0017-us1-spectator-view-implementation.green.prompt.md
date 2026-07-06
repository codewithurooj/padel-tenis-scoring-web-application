---
id: 0017
title: US1 spectator view implementation
stage: green
date: 2026-07-05
surface: agent
model: claude-sonnet-5
feature: 003-spectator-singles-scores
branch: 003-spectator-singles-scores
user: codewithurooj
command: continue implementation of spec 3
labels: ["spectator-view", "polling", "us1", "tdd-green"]
links:
  spec: specs/003-spectator-singles-scores/spec.md
  ticket: null
  adr: history/adr/0003-spectator-view-polling-strategy.md
  pr: null
files:
  - frontend/src/app/matches/[matchId]/watch/page.tsx
  - frontend/src/components/CopySpectatorLinkButton.tsx
  - frontend/src/app/matches/[matchId]/page.tsx
  - frontend/tests/e2e/spectator-view.spec.ts
  - specs/003-spectator-singles-scores/tasks.md
tests:
  - frontend/tests/unit/SpectatorPage.test.tsx (4 tests, red then green)
  - frontend/tests/e2e/spectator-view.spec.ts (2 tests, red then green)
  - frontend/tests/e2e/match-lifecycle.spec.ts (regression, passing)
  - frontend/tests/e2e/reload-state.spec.ts (regression, passing)
  - backend full pytest suite (74 tests, regression, passing)
---

## Prompt

continue implementation of spec 3

## Response snapshot

Confirmed the T001-T003 tests (written in a prior turn) failed for the right reason — the
spectator route didn't exist yet (`Failed to resolve import
"@/app/matches/[matchId]/watch/page"`) — satisfying the TDD red step. Then implemented US1:

- T004: `frontend/src/app/matches/[matchId]/watch/page.tsx` — a read-only spectator route that
  polls `getMatch()` every 3s via `setInterval`, renders `LiveScoreboard` + `PausedBanner` when
  paused, shows "Match not found" on a 404 `ApiError`, and imports zero mutating api-client
  functions (research.md #2).
- T005: `frontend/src/components/CopySpectatorLinkButton.tsx` — copies the spectator URL via
  the Clipboard API with a 2s "Link copied" confirmation state.
- T006: wired `CopySpectatorLinkButton` into the organizer's Live Scoring page header
  (`frontend/src/app/matches/[matchId]/page.tsx`).

Discovered and fixed two issues while getting to green:
1. The spectator header originally duplicated `{team_a_name} vs {team_b_name}` text already
   rendered by `LiveScoreboard`, causing a Playwright strict-mode violation (two elements
   matching the same text). Removed the duplicate from the spectator header — status pill and
   match name only.
2. `spectator-view.spec.ts` (written in a prior turn) assumed a BEST_OF_1 match could be won
   with 4 total points; the scoring engine requires a full 6-game set. Rewrote the
   match-winning sequence to award Team A six straight 4-point games (6-0, no deuces since
   Team B never scores), matching the drive-to-completion pattern already used in
   `match-lifecycle.spec.ts`.

Also had to bring up the local dev stack from cold: started Docker Desktop, confirmed the
existing `backend-postgres-1` container, ran `alembic upgrade head` (needed `DATABASE_URL` set
explicitly — `alembic/env.py` has no fallback default unlike `db.py`), and started the FastAPI
backend on port 8001 (not 8000 — `frontend/.env.local` points there, per
`specs/003-spectator-singles-scores/quickstart.md`).

Final verification: all 4 unit tests, both new e2e spectator tests, both pre-existing e2e
tests (match-lifecycle, reload-state), and the full 74-test backend suite all pass — zero
regressions. Marked T001-T006 complete in `tasks.md`.

## Outcome

- ✅ Impact: User Story 1 (spectator live view) is fully implemented and independently
  testable — any existing match (singles or doubles, any status) can now be watched read-only
  via a shareable `/matches/{id}/watch` link that self-updates within ~3s, with zero backend
  changes.
- 🧪 Tests: 4 unit + 2 e2e new tests green; 2 pre-existing e2e tests and 74 backend tests
  confirmed non-regressed.
- 📁 Files: 1 new route, 1 new component, 1 modified organizer page, 1 corrected e2e test
  file, tasks.md checkboxes updated.
- 🔁 Next prompts: proceed to US2 (singles match support, T007-T014), starting with the
  backend contract/integration tests (T007-T009) per TDD.
- 🧠 Reflection: tests written speculatively in an earlier turn (before the dev stack was
  confirmed runnable) encoded two wrong assumptions — a UI text duplication and a scoring
  shortcut that doesn't match the real engine's win conditions. Both were only caught by
  actually running the tests against the live stack, not by code review alone. Worth always
  running the full red→green cycle against a real running stack before declaring a story done,
  not just trusting a test file's intent.

## Evaluation notes (flywheel)

- Failure modes observed: two self-authored test bugs (strict-mode text collision;
  unrealistic scoring shortcut), both caught and fixed via actual test execution rather than
  static review.
- Graders run and results (PASS/FAIL): TDD red-step check — PASS (confirmed failing for the
  right reason before implementing); green-step full regression sweep — PASS (unit, e2e,
  backend all green).
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): n/a
