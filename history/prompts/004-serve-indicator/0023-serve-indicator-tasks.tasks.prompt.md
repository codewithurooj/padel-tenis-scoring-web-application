---
id: 0023
title: Serve indicator task breakdown
stage: tasks
date: 2026-07-08
surface: agent
model: claude-sonnet-5
feature: 004-serve-indicator
branch: 004-serve-indicator
user: codewithurooj
command: /sp.tasks
labels: [tasks, serve-indicator, tdd, doubles-ordering]
links:
  spec: specs/004-serve-indicator/spec.md
  ticket: null
  adr: null
  pr: null
files:
 - specs/004-serve-indicator/tasks.md
tests:
 - none (tasks stage; no tests run — test tasks specified for implementation phase)
---

## Prompt

/sp.tasks (no additional arguments)

## Response snapshot

Ran `check-prerequisites.ps1 -Json` (FEATURE_DIR resolved, AVAILABLE_DOCS: research.md, data-model.md, contracts/, quickstart.md) and re-read plan.md/spec.md/tasks-template.md already in context. Generated `tasks.md` with 20 tasks across 6 phases, organized by the three user stories from spec.md (US1 organizer view P1, US2 spectator parity P2, US3 undo correctness P3):

- **Phase 1 (Setup, T001-T002)**: `Player.slot` model field + Alembic migration — the schema foundation research.md flagged as needed before rotation logic can be durable.
- **Phase 2 (Foundational, T003-T009, blocking)**: failing unit tests first (T003, per Constitution Principle I) then `scoring_engine/serve.py`'s `derive_current_server` (T004), API schema additions (T005, T006, T009), and `match_service.py` wiring to assign/read `slot` and resolve `server` on every response (T007, T008). This phase alone makes every `MatchDetail` response correct — nothing user-facing depends on later phases for correctness.
- **Phase 3 (US1, T010-T013)**: contract + integration test extensions, then the one frontend change — rendering the indicator in the shared `LiveScoreboard.tsx`.
- **Phase 4 (US2, T014-T015)**: mostly verification (T015 is a confirm-not-build task) since `LiveScoreboard` is already shared between the organizer and spectator screens — called out explicitly in the Notes so this isn't read as an oversight.
- **Phase 5 (US3, T016-T017)**: contract/integration test extensions for undo across game/set/tie-break boundaries; noted that core undo-correctness is already covered by T003's unit tests since `derive_current_server` is undo-correct by construction (pure replay over whatever event log currently exists).
- **Phase 6 (Polish, T018-T020)**: quickstart.md manual run, a grep-based FR-004 (no manual override) verification, and a full regression pytest run.

Documented parallel opportunities (T003/T005/T006/T009 across different files; US1 and US3 phases can run concurrently since they touch disjoint files) and two implementation-strategy paths (MVP-first stopping after US1; incremental delivery through all three stories). Verified via grep that all 20 tasks match the required `- [ ] T### [P?] [Story?] Description` checklist format with concrete file paths.

## Outcome

- ✅ Impact: `tasks.md` ready for execution via `/sp.implement` or manual work-through.
- 🧪 Tests: none run this stage; 9 of 20 tasks are test tasks (T003, T010-T012, T014, T016-T017) specified to be written and failing before their corresponding implementation tasks, per Constitution Principle I.
- 📁 Files: `specs/004-serve-indicator/tasks.md`.
- 🔁 Next prompts: `/sp.implement` to execute the task list; `/sp.analyze` first if a cross-artifact consistency check against spec.md/plan.md is wanted before implementation begins.
- 🧠 Reflection: The Foundational phase (T003-T009) is unusually load-bearing for this feature — because the server-derivation logic and its API exposure are shared by all three user stories, doing the schema+logic+API work there (rather than duplicating slices of it into each story phase) keeps US1/US2/US3 genuinely independent and matches how research.md already described the single shared `LiveScoreboard` component collapsing most of US2's cost.

## Evaluation notes (flywheel)

- Failure modes observed: none — `check-prerequisites.ps1` ran cleanly.
- Graders run and results (PASS/FAIL): Task format validation — PASS (all 20 tasks grep-verified against the required checklist pattern).
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): none needed.
