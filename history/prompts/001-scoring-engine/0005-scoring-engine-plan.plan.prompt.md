---
id: 0005
title: Scoring engine implementation plan
stage: plan
date: 2026-07-02
surface: agent
model: claude-sonnet-5
feature: 001-scoring-engine
branch: 001-scoring-engine
user: fatimaurooj152@gmail.com
command: /sp.plan
labels: ["plan", "scoring-engine", "architecture", "tdd"]
links:
  spec: specs/001-scoring-engine/spec.md
  ticket: null
  adr: null
  pr: null
files:
 - specs/001-scoring-engine/plan.md
 - specs/001-scoring-engine/research.md
 - specs/001-scoring-engine/data-model.md
 - specs/001-scoring-engine/contracts/scoring-engine-interface.md
 - specs/001-scoring-engine/quickstart.md
 - CLAUDE.md
tests:
 - none (plan/design-only change; unit tests to be authored during /sp.tasks + /sp.implement per TDD principle)
---

## Prompt

001-scoring-engine

## Response snapshot

Ran `/sp.plan` for the `001-scoring-engine` feature. The repo's active git branch was
`002-match-management` (unborn HEAD, no commits yet), so `setup-plan.ps1 -Json` was
re-run with `$env:SPECIFY_FEATURE = "001-scoring-engine"` (the script's documented
override) to target the correct feature directory regardless of current branch, rather
than switching branches unprompted.

Filled Technical Context in `specs/001-scoring-engine/plan.md`: Python 3.11, stdlib-only
(`dataclasses`/`enum`) plus `pytest` for tests, no storage/API/UI in this feature (engine
is in-memory, single-match-scoped, consumed later by `002-match-management`). Built a
Constitution Check gate table against all 6 principles — full PASS/N/A, no violations, no
Complexity Tracking entries needed; re-confirmed PASS after Phase 1 design.

Phase 0 (`research.md`): since the spec had no remaining NEEDS CLARIFICATION markers,
documented the four load-bearing design decisions instead: (1) undo via per-event
`ScoreState` snapshots rather than replay or reverse-decrement logic, for O(1) undo and
to avoid needing an error-prone "inverse" of deuce/tie-break transitions; (2) frozen
dataclasses + Enum instead of Pydantic/ORM, keeping the engine dependency-free; (3) a
single `ScoringEngine` class as the only mutation surface, enforcing FR-016 structurally;
(4) pytest with parametrized, table-driven tests mapped to project-requirements.md §9's
scoring logic table.

Phase 1: `data-model.md` defines `MatchConfig`, `ScoreState`, `ScoreEvent` plus the
`Team`/`MatchType`/`MatchStatus`/`PointDisplay` enums, their validation invariants, and a
full state-transition diagram (point progression → deuce/advantage → game win → set
win/tie-break trigger → match completion/lockout → undo). Since this feature has no
HTTP API (SC-003), `contracts/scoring-engine-interface.md` documents the public Python
interface (`ScoringEngine.__init__/award_point/undo/state/events`) as the contract
`002-match-management` will integration-test against instead of an OpenAPI schema.
`quickstart.md` gives setup/pytest-run instructions, a manual REPL smoke test, and an
acceptance checklist tracing back to spec.md's US1–US5.

Ran `update-agent-context.ps1 -AgentType claude` to sync tech stack into `CLAUDE.md`; the
script reported success but was a silent no-op because this project's `CLAUDE.md` (a
heavily customized SDD rules file) lacked the `## Active Technologies` / `## Recent
Changes` / `<!-- MANUAL ADDITIONS -->` markers the script's parser requires. Manually
added those sections in the same style as the template so both this run's effect is
captured and future `/sp.plan` runs on this repo will find the markers and update
in-place correctly.

## Outcome

- ✅ Impact: Full Phase 0/1 design complete for the scoring engine — architecture, data model, public interface contract, and quickstart are ready for `/sp.tasks` to generate implementation tasks.
- 🧪 Tests: none yet — this command produces design artifacts only; TDD test authoring begins with `/sp.tasks` + `/sp.implement` per Constitution Principle I.
- 📁 Files: specs/001-scoring-engine/plan.md; specs/001-scoring-engine/research.md; specs/001-scoring-engine/data-model.md; specs/001-scoring-engine/contracts/scoring-engine-interface.md; specs/001-scoring-engine/quickstart.md; CLAUDE.md
- 🔁 Next prompts: /sp.tasks to generate the dependency-ordered task list from these artifacts; optionally /sp.adr if the undo-via-snapshot or engine-class-boundary decisions warrant a recorded ADR before implementation.
- 🧠 Reflection: The branch/feature mismatch (on `002-match-management`, planning `001-scoring-engine`) was resolved cleanly via `SPECIFY_FEATURE` env override rather than switching branches, keeping the user's working tree untouched. Flagging the `update-agent-context.ps1` marker gap fixed for this and future runs rather than leaving a silent no-op.

## Evaluation notes (flywheel)

- Failure modes observed: `update-agent-context.ps1 -AgentType claude` reports "✓ Agent context update completed successfully" even when it makes zero edits, because `CLAUDE.md` lacked the `## Active Technologies` section its regex-based updater requires — a silent no-op disguised as success.
- Graders run and results (PASS/FAIL): Constitution Check gate — PASS (all 6 principles, pre- and post-Phase-1-design); no NEEDS CLARIFICATION markers remained, so Phase 0 gate — PASS.
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): Have `update-agent-context.ps1` (or a wrapper) detect a missing `## Active Technologies` marker and warn/fail loudly instead of reporting success, so future plan runs don't silently skip the CLAUDE.md sync step.
