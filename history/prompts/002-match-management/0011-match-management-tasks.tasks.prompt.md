---
id: 0011
title: Match management task breakdown
stage: tasks
date: 2026-07-02
surface: agent
model: claude-sonnet-5
feature: 002-match-management
branch: 002-match-management
user: fatimaurooj152@gmail.com
command: /sp.tasks
labels: ["tasks", "match-management", "tdd", "user-stories"]
links:
  spec: specs/002-match-management/spec.md
  ticket: null
  adr: history/adr/0002-scoring-action-idempotency-model.md
  pr: null
files:
 - specs/002-match-management/tasks.md
tests:
 - none (task planning only; tests themselves are specified as T022-T024, T033-T036, T043-T046, T050-T052, T054-T055, T059-T060, T065-T067, T073-T074 for /sp.implement to author)
---

## Prompt

002-match-management

## Response snapshot

Ran `/sp.tasks` for `002-match-management`. `check-prerequisites.ps1 -Json` confirmed
research.md, data-model.md, contracts/, and quickstart.md were all present. Loaded
plan.md (tech stack, project structure), spec.md (7 user stories: US1-US4 at P1, US5-US6
at P2, US7 at P3), data-model.md (6 entities including the ADR-0002 AppliedUndoRequest
table), and contracts/openapi.yaml (8 endpoints).

Decided tests are REQUIRED (not the template's default-optional stance) because
Constitution Principle I mandates TDD, Principle VI mandates contract+integration tests at
every API/engine boundary, and spec.md SC-003 explicitly requires integration tests against
real persistence — this is stated up front in the tasks.md Tests section rather than left
ambiguous.

Generated 76 tasks (T001-T076) across 10 phases: Setup (7), Foundational (14, including all
6 SQLModel entities and the DB/API/frontend skeletons), then one phase per user story in
priority order (US1 Create match through US7 Pause/resume), plus a Polish phase. Mapped
each contracts/openapi.yaml endpoint to its owning story (POST/GET /matches and GET
/matches/{id} to US1 since US1 needs both to show the create-match redirect target and later
stories reuse GET; points->US2; undo->US3; end->US5; list->US6; pause/resume->US7).
Extracted the shared engine-rehydration helper (`_load_engine_for_match`, data-model.md's
"Rehydration" section) as its own task (T037) under US2 since it's the first story that
needs it, with US3/US5/US7 tasks explicitly depending on it rather than re-deriving it.

Each user-story phase follows tests-first-then-implementation ordering per the template,
with [P] markers only where files genuinely don't conflict and no unresolved dependency
exists (e.g., the 4 model files in Foundational are parallel; the API route task is not
parallel with the service task it depends on). Documented cross-story dependencies
explicitly in the Dependencies section (US2/US3 need US1's match to exist; US4 needs US2/US3
to have produced events to reload; US5/US7 need US2's rehydration helper) since the spec's
own Independent Test criteria assume a match already exists for every story after US1.

## Outcome

- ✅ Impact: Complete, dependency-ordered, immediately executable task list for all 7 user stories plus setup/foundational/polish phases, ready for `/sp.implement`.
- 🧪 Tests: none run — this command only specifies test tasks (28 contract/integration/e2e test tasks embedded across the 7 story phases plus 2 in Polish); actual test authoring and TDD red-green cycles begin with `/sp.implement`.
- 📁 Files: specs/002-match-management/tasks.md
- 🔁 Next prompts: /sp.implement to execute Phase 1 (Setup) through Phase 3 (US1) first for the MVP checkpoint, then continue incrementally through US2-US7 and Polish.
- 🧠 Reflection: Treating "tests optional" as overridden by the constitution's non-negotiable TDD principle (rather than defaulting to the template's optional stance) was a judgment call worth stating explicitly in the file itself so /sp.implement doesn't second-guess whether to skip test tasks.

## Evaluation notes (flywheel)

- Failure modes observed: none — all four prerequisite design docs (research/data-model/contracts/quickstart) were present and consistent with each other, so no gaps needed to be flagged back to the user before generating tasks.
- Graders run and results (PASS/FAIL): Checklist-format validation — PASS (every task line has checkbox, sequential ID, correct [P]/[Story] placement, and an exact file path). Independent-testability check — PASS (each story phase's Independent Test line is copied verbatim from spec.md and its tasks are sufficient to satisfy it, modulo the documented light cross-story dependencies).
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): When /sp.implement runs, verify the T037 rehydration helper's contract (used by US2/US3/US5/US7) gets its own focused unit/integration test before those four consumers are implemented against it, since it's the single highest-leverage piece of shared logic in this task list.
