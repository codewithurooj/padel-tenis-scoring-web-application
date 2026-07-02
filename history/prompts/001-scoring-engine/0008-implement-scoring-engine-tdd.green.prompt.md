---
id: 0008
title: Implement scoring engine via TDD
stage: green
date: 2026-07-02
surface: agent
model: claude-sonnet-5
feature: 001-scoring-engine
branch: 002-match-management
user: fatimaurooj152@gmail.com
command: /sp.implement
labels: ["implement", "scoring-engine", "tdd", "python"]
links:
  spec: specs/001-scoring-engine/spec.md
  ticket: null
  adr: history/adr/0001-undo-history-storage-model.md
  pr: null
files:
 - backend/pyproject.toml
 - backend/src/__init__.py
 - backend/src/scoring_engine/__init__.py
 - backend/src/scoring_engine/models.py
 - backend/src/scoring_engine/engine.py
 - backend/tests/__init__.py
 - backend/tests/unit/__init__.py
 - backend/tests/unit/test_scoring_engine.py
 - .gitignore
 - specs/001-scoring-engine/tasks.md
 - specs/001-scoring-engine/quickstart.md
tests:
 - backend/tests/unit/test_scoring_engine.py (28 tests, all passing)
---

## Prompt

001-scoring-engine

## Response snapshot

Ran `/sp.implement` for `001-scoring-engine`. Branch was `002-match-management`, so
`check-prerequisites.ps1 -Json -RequireTasks -IncludeTasks` was re-run via the PowerShell
tool with `$env:SPECIFY_FEATURE = "001-scoring-engine"` to resolve FEATURE_DIR correctly.
The checklists/requirements.md gate was 16/16 complete (PASS), so implementation proceeded
without confirmation.

Executed all 36 tasks (T001-T036) across 8 phases from tasks.md, in strict TDD red-green
order per phase:
- Phase 1 (Setup): backend/src/scoring_engine + backend/tests/unit scaffolding,
  pyproject.toml with pytest config (testpaths=tests); confirmed 0-tests-collected
  checkpoint.
- Phase 2 (Foundational): Team/MatchType/MatchStatus/PointDisplay enums, frozen
  MatchConfig/ScoreState/ScoreEvent dataclasses (models.py), ScoringEngine skeleton with
  state/events read-only properties (engine.py), package exports (__init__.py). Added
  backend/src/__init__.py so `from src.scoring_engine import ...` (per quickstart.md)
  resolves correctly under pytest's rootdir-based import.
- Phases 3-7 (US1-US5): for each user story, wrote failing tests first, ran pytest to
  confirm red, then implemented the minimum `award_point`/`undo` logic to go green.
  Notably: Deuce/Advantage needed no special-case engine code — it falls out of
  `ScoreState.display_points()` deriving from raw point counts once both reach >=3;
  tie-break mode is a separate `_award_tie_break_point` branch (win at 7+, lead 2,
  resets to normal mode + increments the set on win, per data-model.md); match
  completion is a shared `_apply_match_completion` step checked after every point;
  `undo()` uses the ADR-0001 snapshot-restore approach (pop last ScoreEvent, restore to
  new-last event's `resulting_state` or the stored initial state).
- Phase 8 (Polish): confirmed module docstrings, added an FR/edge-case -> test coverage
  comment block at the top of the test file (SC-001/SC-002), ran the full suite
  (28/28 passing, 0 skips), and executed the quickstart.md manual REPL smoke test.

Found and fixed a real bug in quickstart.md's own smoke-test script during manual
verification: the "drive to deuce" sequence (1 initial point to A, then 3 more to A
before any to B) actually triggers a premature 4-0 game win for A rather than reaching
deuce, since points_a hits 4 with a 4-point lead before B ever scores. Corrected the loop
count to 2 (matching the 1 point already awarded) and re-verified the corrected sequence
reaches Deuce -> Advantage A -> undo back to Deuce as documented. Checked off the
quickstart.md Acceptance checklist (all 5 user stories) with a note on how it was
verified. Also created `.gitignore` (git repo had none) covering Python/Node/env/editor
artifacts, since `backend/` introduced the first ignorable build/cache paths.

## Outcome

- ✅ Impact: `001-scoring-engine` is feature-complete per spec.md — a pure, stdlib-only Python state machine (`backend/src/scoring_engine/`) implementing points→games→sets→tie-break→match progression and undo, with zero UI/DB/transport dependency (SC-003), ready for `002-match-management` to import and wrap.
- 🧪 Tests: `cd backend && py -m pytest tests/unit/test_scoring_engine.py -v` — 28/28 passed, 0 skipped, 0 failed.
- 📁 Files: backend/{pyproject.toml, src/__init__.py, src/scoring_engine/{__init__.py,models.py,engine.py}, tests/__init__.py, tests/unit/{__init__.py,test_scoring_engine.py}}; .gitignore (new); specs/001-scoring-engine/{tasks.md (all T001-T036 checked off), quickstart.md (doc bug fixed, checklist checked off)}.
- 🔁 Next prompts: `002-match-management` can now depend on `backend/src/scoring_engine` per its own plan/tasks; consider a follow-up PHR/commit to land this on its own `001-scoring-engine` branch rather than the current `002-match-management` working branch.
- 🧠 Reflection: TDD-per-phase (red confirmed via AttributeError/assertion failures before each implementation task) caught the deuce/advantage logic naturally falling out of derived display logic rather than needing dedicated state — a smaller design than initially expected. The quickstart.md doc bug was only caught by literally executing the REPL script rather than trusting the written comments, reinforcing the value of the manual smoke-test step in Phase 8.

## Evaluation notes (flywheel)

- Failure modes observed: quickstart.md's "drive to deuce" example script was miscounted (documentation bug, not implementation bug) — fixed in place with a one-line comment explaining the off-by-one relative to the already-awarded first point.
- Graders run and results (PASS/FAIL): pytest full suite — PASS (28/28); TDD red-before-green discipline — PASS (verified failing output captured before every implementation task across all 5 user stories); FR/edge-case coverage cross-check (T034) — PASS (all FR-001-FR-017 and all 6 listed edge cases mapped to at least one test).
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): When `002-match-management`'s branch situation is resolved, actually check out `001-scoring-engine` before merging so this feature's commit history isn't recorded against the sibling feature's branch.
