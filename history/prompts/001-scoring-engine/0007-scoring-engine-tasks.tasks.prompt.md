---
id: 0007
title: Scoring engine task breakdown
stage: tasks
date: 2026-07-02
surface: agent
model: claude-sonnet-5
feature: 001-scoring-engine
branch: 002-match-management
user: fatimaurooj152@gmail.com
command: /sp.tasks
labels: ["tasks", "scoring-engine", "tdd"]
links:
  spec: specs/001-scoring-engine/spec.md
  ticket: null
  adr: history/adr/0001-undo-history-storage-model.md
  pr: null
files:
 - specs/001-scoring-engine/tasks.md
tests:
 - none (task-list generation only; failing tests are authored task-by-task during /sp.implement per TDD principle)
---

## Prompt



## Response snapshot

Ran `/sp.tasks` for `001-scoring-engine`. The active git branch was `002-match-management`,
so `check-prerequisites.ps1 -Json` was re-run with `$env:SPECIFY_FEATURE =
"001-scoring-engine"` (same override used during `/sp.plan`) to resolve the correct
FEATURE_DIR rather than switching branches. Loaded plan.md, spec.md, research.md,
data-model.md, contracts/scoring-engine-interface.md, and quickstart.md as inputs.

Generated `specs/001-scoring-engine/tasks.md` with 36 tasks (T001–T036) across 8 phases:
Setup (project scaffolding), Foundational (enums + MatchConfig/ScoreState/ScoreEvent
dataclasses + ScoringEngine skeleton — blocking, shared by all stories), then one phase
per user story in spec.md priority order (US1 point/deuce/advantage, US2 set/tie-break
trigger, US3 tie-break scoring, US4 match completion/lockout, US5 undo), then Polish
(coverage cross-check against SC-001/SC-002, quickstart validation).

Departed from the tasks-template default in two explicit ways, both called out in the
file: (1) tests are marked NOT optional — Constitution Principle I and the plan's
Constitution Check both mandate a failing unit test before each rule's implementation, so
every story phase is test-task(s) → implementation task(s), strict red-green order; (2)
`[P]` parallel markers are used sparingly (only Setup's T002/T003 and Polish's docstring
task) because nearly every task touches one of two shared files
(`backend/src/scoring_engine/engine.py` and the single
`backend/tests/unit/test_scoring_engine.py`) by design — this is a single cohesive state
machine, not a set of independently-parallelizable endpoints, and the Dependencies section
explains why user stories must be implemented sequentially (P1→P1→P1→P1→P2) even though
each has its own independent acceptance-scenario test coverage.

## Outcome

- ✅ Impact: `001-scoring-engine` has a complete, dependency-ordered, TDD-sequenced task list ready for `/sp.implement`; MVP scope (User Story 1) and full incremental delivery path through US5 + Polish are both defined.
- 🧪 Tests: none yet — this command produced the task list only; each task pair (test task → implementation task) will be executed red-then-green during `/sp.implement`.
- 📁 Files: specs/001-scoring-engine/tasks.md
- 🔁 Next prompts: /sp.implement to execute T001–T036 in order, starting with Setup/Foundational, then US1 (MVP) through US5, then Polish.
- 🧠 Reflection: The branch/feature mismatch was resolved the same way as the prior /sp.plan run (SPECIFY_FEATURE override, no branch switch), keeping this a repeatable pattern for the rest of this feature's lifecycle until the branch is actually switched or merged.

## Evaluation notes (flywheel)

- Failure modes observed: none — `check-prerequisites.ps1 -Json` correctly resolved FEATURE_DIR and AVAILABLE_DOCS once SPECIFY_FEATURE was set.
- Graders run and results (PASS/FAIL): Task-format validation — PASS (every task follows `- [ ] T### [P?] [Story?] Description with file path`); prerequisite-doc coverage — PASS (plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md all consumed).
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): Once `002-match-management`'s branch/worktree situation is resolved, consider actually checking out `001-scoring-engine` as its own branch before `/sp.implement` so PHR `branch:` fields stop recording the working branch instead of the feature branch.
