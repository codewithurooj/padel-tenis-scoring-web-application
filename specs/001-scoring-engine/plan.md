# Implementation Plan: Scoring Engine

**Branch**: `001-scoring-engine` | **Date**: 2026-07-02 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-scoring-engine/spec.md`

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Build a pure, framework-agnostic Python state machine that derives padel/tennis-style
scoring (points → games → sets → match) from an append-only, immutable log of point-award
events. The engine exposes exactly two mutating actions (award a point, undo the last
event) plus read-only state access, and has zero dependency on UI, HTTP, or persistence —
it is a library the future `002-match-management` feature calls and wraps with an API and
database. State is always derivable by replaying/snapshotting the event log, which is what
makes undo (FR-013–FR-015) correct and simple.

## Technical Context

**Language/Version**: Python 3.11 (per constitution Principle IV backend stack)
**Primary Dependencies**: None beyond the standard library (`dataclasses`, `enum`) for the
engine itself; `pytest` as a dev/test dependency. No FastAPI/SQLModel/DB in this feature —
those belong to the consuming `002-match-management` feature.
**Storage**: N/A — engine is in-memory only for the lifetime of one `ScoringEngine`
instance; persisting `score_event` rows is explicitly out of scope here (spec Assumptions:
"persistence... belong to the consuming match-management feature").
**Testing**: pytest, unit-only (no contract/integration tests in this feature — see
Constitution Check below).
**Target Platform**: Backend Python library, later imported by a FastAPI service (Linux
server / Render), but runnable and testable standalone with no server.
**Project Type**: Single library module, pre-positioned under `backend/` since the overall
product is a web app (Next.js + FastAPI per Principle IV) that will grow a `backend/`
tree in `002-match-management`; this feature only adds the engine, not the API/DB layers.
**Performance Goals**: `award_point` and `undo` are pure in-memory operations with no I/O;
each MUST complete in well under 1ms so they never contribute perceptible latency to the
"≤2 taps" Live Scoring UX goal (Principle V) once wrapped by an API.
**Constraints**: Zero dependency on UI/transport/DB (SC-003); fully deterministic; state
MUST always be reconstructable from the event log alone (Principle II); no direct state
mutation outside the two defined actions (FR-016).
**Scale/Scope**: Single-match scope — one `ScoringEngine` instance manages one match's
event log and derived state; no concurrency or multi-match concerns (spec Assumptions).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Applies to this feature? | Gate status |
|---|---|---|
| I. Test-First Development (NON-NEGOTIABLE) | Yes — this is the scoring engine itself | PASS (planned): `/sp.tasks` MUST sequence a failing unit test before each rule's implementation; exhaustive coverage of deuce loops, tie-break win-by-2, undo-across-boundaries, match-lockout is required by SC-001/SC-002 |
| II. Programmatic Score Integrity | Yes | PASS (by design): only two mutating entry points (`award_point`, `undo`); every mutation appends an immutable `ScoreEvent` (FR-012, FR-016) |
| III. Simplicity / No Over-Engineering (NON-NEGOTIABLE) | Yes | PASS: stdlib-only, no DB/API/framework pulled into this feature; no player stats/leaderboards/tournament logic touched |
| IV. Approved Technology Stack | Yes (backend language choice) | PASS: Python + pytest matches the approved backend stack; no deviation, no ADR needed |
| V. Mobile-First, Zero-Friction UX | No — this feature has no UI | N/A (owned by `002-match-management`'s Live Scoring screen) |
| VI. Integration & Contract Testing | Partial | PASS (scoped down): no HTTP/DB boundary exists in this feature, so no contract/integration tests are required here; the public engine interface documented in `contracts/` becomes the contract the future API layer integration-tests against |

No violations requiring Complexity Tracking justification.

**Post-Phase 1 re-check**: Design artifacts (`data-model.md`, `contracts/`,
`quickstart.md`) introduced no new dependency, storage, API, or UI surface beyond what
Technical Context already declared — the gate table above is unchanged and remains a
full PASS/N/A after design. No new Complexity Tracking entries required.

## Project Structure

### Documentation (this feature)

```text
specs/001-scoring-engine/
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output (/sp.plan command)
├── data-model.md        # Phase 1 output (/sp.plan command)
├── quickstart.md        # Phase 1 output (/sp.plan command)
├── contracts/           # Phase 1 output (/sp.plan command)
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)

```text
backend/
├── src/
│   └── scoring_engine/
│       ├── __init__.py     # public exports: ScoringEngine, MatchConfig, ScoreState, ScoreEvent
│       ├── models.py       # MatchConfig, ScoreState, ScoreEvent, enums (PointDisplay, MatchStatus)
│       └── engine.py       # ScoringEngine: award_point(), undo(), state (pure, no I/O)
└── tests/
    └── unit/
        └── test_scoring_engine.py   # covers every FR + edge case (SC-001, SC-002, SC-004)
```

**Structure Decision**: Single-library layout (Option 1, pre-positioned under `backend/`).
The overall product is a web app (Next.js frontend + FastAPI backend, Principle IV), and
`002-match-management` will later add `backend/src/api/`, `backend/src/services/`, and a
`frontend/` tree that both depend on this module. This feature only creates
`backend/src/scoring_engine/` and its unit tests — no `api/`, `services/`, or `frontend/`
directories are created here, since this feature has no UI or transport layer (SC-003).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations — Constitution Check above is a full PASS/N/A. Table intentionally empty.
