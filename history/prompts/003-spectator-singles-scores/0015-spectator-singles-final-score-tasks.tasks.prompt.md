---
id: 0015
title: Spectator singles final score tasks
stage: tasks
date: 2026-07-05
surface: agent
model: claude-sonnet-5
feature: 003-spectator-singles-scores
branch: 003-spectator-singles-scores
user: codewithurooj
command: /sp.tasks
labels: ["spectator-view", "singles-matches", "final-score-breakdown", "tasks", "spec-correction"]
links:
  spec: specs/003-spectator-singles-scores/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/003-spectator-singles-scores/tasks.md
  - specs/003-spectator-singles-scores/spec.md
  - specs/003-spectator-singles-scores/plan.md
  - specs/003-spectator-singles-scores/quickstart.md
tests:
  - none (task-generation stage; no code changes)
---

## Prompt

(No additional user input — `/sp.tasks` invoked with an empty argument, applying to the
already-drafted plan.md/spec.md/research.md/data-model.md/contracts for
003-spectator-singles-scores.)

## Response snapshot

Ran `check-prerequisites.ps1 -Json` (all docs present: research.md, data-model.md, contracts/,
quickstart.md). Before generating tasks, read the actual current frontend code
(`MatchList.tsx`, `CreateMatchForm.tsx`) to ground task descriptions in reality, and caught a
factual error carried over from the spec/plan stages: spec.md and plan.md both claimed the
Home screen's match lists show player names, but `MatchList.tsx` only ever renders
`MatchSummary` (team names + status, no player fields) — this was equally true for doubles in
002, not something 003 regresses. Corrected spec.md (FR-010, FR-013, User Story 2/3 acceptance
scenarios, SC-004/SC-005), plan.md's Project Structure (removed an incorrect "MatchList.tsx
MODIFIED" line), and quickstart.md's step 5 to accurately state that only the Live Scoring page
and spectator view show player names / the final score breakdown — the Home list row itself is
unaffected by this feature.

Generated `tasks.md`: Phases 1–2 (Setup/Foundational) explicitly marked "not required" —
grounded in plan.md's confirmed zero-new-dependency, zero-migration scope, and the discovery
that all three user stories are **mutually independent** (no shared new prerequisite exists
across them, unlike 002 where later stories depended on US1's `create_match`). 24 tasks total
across US1 (T001–T006, spectator view), US2 (T007–T014, singles support), US3 (T015–T021,
final score breakdown), and Polish (T022–T024). Tests-first ordering enforced per Constitution
Principle I throughout. Flagged the one real cross-story coordination point: US2 (T014) and
US3 (T021) both edit `LiveScoreboard.tsx` with small additive changes — noted for
sequencing/merge-conflict awareness, not a design dependency.

Registered 4 session tasks (#10–#13) mirroring the phase structure, matching how 002's
implementation was tracked.

## Outcome

- ✅ Impact: `specs/003-spectator-singles-scores/tasks.md` ready for implementation. All three
  stories can be built and shipped in any order or in parallel — genuinely higher independence
  than 002's task graph.
- 🧪 Tests: none (task-generation stage).
- 📁 Files: tasks.md (new); spec.md, plan.md, quickstart.md (corrected — see above).
- 🔁 Next prompts: begin implementation (US1 first per spec.md priority, or any order per the
  independence noted above). Before backend work starts, still pending: user decision on the
  polling-vs-WebSockets ADR suggestion raised at the end of `/sp.plan`.
- 🧠 Reflection: grounding task generation in the actual current component code (not just the
  spec/plan documents) caught a real inaccuracy that would have produced a task
  ("MatchList.tsx MODIFIED — player display uses variable-length join") targeting a change that
  made no sense against the real file. Worth continuing to verify claims about existing UI
  against actual source before finalizing tasks, not just trusting the plan's own prose.

## Evaluation notes (flywheel)

- Failure modes observed: spec.md/plan.md (both authored in this same session, prior stages)
  contained an unverified claim about Home screen match lists showing player names that didn't
  match the real `MatchList.tsx`/`MatchSummary` shape. Caught and corrected before task
  generation proceeded, rather than propagating into task descriptions.
- Graders run and results (PASS/FAIL): n/a for this stage (no automated grader for task
  generation); manual cross-check of corrected spec.md against real component code — PASS.
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): when a spec/plan claims specific existing UI
  behavior, read the referenced component file during that same stage (not deferred to
  /sp.tasks) to catch this class of error one stage earlier.
