---
id: 0018
title: US2 singles match support implementation
stage: green
date: 2026-07-05
surface: agent
model: claude-sonnet-5
feature: 003-spectator-singles-scores
branch: 003-spectator-singles-scores
user: codewithurooj
command: continue implementation of spec 3
labels: ["singles", "match-creation", "us2", "tdd-green"]
links:
  spec: specs/003-spectator-singles-scores/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - backend/tests/contract/test_create_match_singles_contract.py
  - backend/tests/integration/test_create_singles_match.py
  - backend/tests/integration/test_singles_display_everywhere.py
  - backend/src/api/schemas.py
  - frontend/src/components/CreateMatchForm.tsx
  - frontend/src/lib/api-client.ts
  - frontend/src/components/LiveScoreboard.tsx
  - frontend/tests/e2e/singles-match.spec.ts
  - specs/003-spectator-singles-scores/tasks.md
tests:
  - backend/tests/contract/test_create_match_singles_contract.py (5 tests, red then green)
  - backend/tests/integration/test_create_singles_match.py (1 test, red then green)
  - backend/tests/integration/test_singles_display_everywhere.py (1 test, red then green)
  - frontend/tests/e2e/singles-match.spec.ts (2 tests, new, not in tasks.md's required list but
    added for T012's UI toggle since it had zero automated coverage otherwise)
  - backend full pytest suite (81 tests, regression, passing)
  - frontend full e2e suite (6 tests, regression, passing)
---

## Prompt

continue implementation of spec 3

## Response snapshot

Implemented US2 (singles match support, T007-T014) following the same TDD red-green cycle as
US1.

Wrote T007-T009 first: a contract test file covering singles (1 player/team) acceptance,
doubles acceptance, and 422 rejection for mismatched/zero/three-player arrays; an integration
test confirming a singles match persists exactly 1 `Player` row per `Team`; and an integration
test confirming `GET /matches/{id}` returns the correct player-name arrays for both
cardinalities. While writing T009 I found the task's original description ("`GET /matches/{id}`
and `GET /matches` responses ... return exactly 1 player name per team") doesn't match the
actual `MatchSummary` schema — the list route has never included player fields at all, for
either cardinality, since 002 (same class of pre-existing factual gap caught earlier during
`/sp.tasks`). Scoped the test to what's actually true rather than asserting a claim the code
doesn't back.

Confirmed red (the singles-201 case failed with 422 under the old `min_length=2` constraint),
then implemented:
- T010: relaxed `team_a_players`/`team_b_players` to `min_length=1, max_length=2` on
  `CreateMatchRequest`, added a `model_validator` rejecting mismatched array lengths, in
  `backend/src/api/schemas.py`.
- T011: confirmed `match_service.create_match` already generalizes over any submitted length
  via `enumerate` — no code change needed.
- T012: added a Singles/Doubles format toggle to `CreateMatchForm`, conditionally rendering 1
  vs. 2 player-name fields per team and submitting the correspondingly-sized arrays; doubles
  remains the default so existing e2e tests' field-index assumptions stay valid.
- T013: relaxed `team_a_players`/`team_b_players` from the fixed `[string, string]` tuple to
  `string[]` in `api-client.ts`.
- T014: relaxed `LiveScoreboard`'s `players` prop to `string[]`.

Added a new Playwright e2e test (`singles-match.spec.ts`) for T012's toggle behavior — not in
tasks.md's originally-listed test set (only T007-T009 backend tests were required-first), but
added since the new UI toggle otherwise had zero automated coverage, per the standing
instruction to verify UI changes in a real browser before calling them done.

While verifying in the real (non-mocked) dev stack, hit two environment issues unrelated to the
feature code: (1) the backend uvicorn process from the US1 checkpoint was still running the
pre-T010 schema (started without `--reload`, so the schema edit never took effect) — the
singles e2e test failed with a live 422 until the process was restarted; (2) a `pkill` via Git
Bash didn't actually terminate the Windows uvicorn subprocess (job-control mismatch between Git
Bash and native Windows processes) — had to find and kill it by PID via
`Get-NetTCPConnection`/`Stop-Process` in PowerShell, then relaunch via `Start-Process` instead
of `nohup ... &` for reliability on this platform.

## Outcome

- ✅ Impact: User Story 2 (singles match support) is fully implemented — organizers can create
  1v1 matches via a Singles/Doubles toggle, the backend accepts and persists 1-or-2-player
  teams with no DB migration, and every display (Live Scoring, spectator view) shows the
  correct player count with no blank slot. Doubles behavior is provably unchanged (dedicated
  regression test + full existing suite green).
- 🧪 Tests: 7 new backend tests green (5 contract + 2 integration), 2 new e2e tests green;
  full 81-test backend suite and full 6-test e2e suite confirmed non-regressed.
- 📁 Files: 1 schema change, 1 form component change (toggle + conditional fields), 2 type
  relaxations (api-client, LiveScoreboard), 3 new backend test files, 1 new e2e test file,
  tasks.md checkboxes updated.
- 🔁 Next prompts: proceed to US3 (final score breakdown, T015-T021), starting with
  `set_history.py`'s unit tests per TDD — this is the story most exercising the constitution's
  "no new scoring arithmetic, read-only derivation" principle.
- 🧠 Reflection: two platform-specific process-management gotchas (uvicorn needs `--reload` or
  an explicit restart to pick up schema edits; Git Bash `pkill` doesn't reliably kill native
  Windows child processes — use PowerShell `Stop-Process` by PID instead) are worth remembering
  for the rest of this session and future ones in this repo on Windows.

## Evaluation notes (flywheel)

- Failure modes observed: one stale-process false negative (fixed via correct process
  management, not a code bug) and one pre-existing task-description inaccuracy caught and
  corrected before it became a wrong test assertion (same pattern as the earlier spec.md/
  plan.md correction).
- Graders run and results (PASS/FAIL): TDD red-step check — PASS; green-step full regression
  sweep (backend pytest, frontend vitest, frontend playwright) — PASS.
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): consider adding `--reload` as the default backend
  dev-start incantation project-wide to avoid repeating the stale-process issue in US3.
