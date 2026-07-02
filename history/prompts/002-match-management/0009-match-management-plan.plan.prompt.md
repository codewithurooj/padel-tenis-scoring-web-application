---
id: 0009
title: Match management implementation plan
stage: plan
date: 2026-07-02
surface: agent
model: claude-sonnet-5
feature: 002-match-management
branch: 002-match-management
user: fatimaurooj152@gmail.com
command: /sp.plan
labels: ["plan", "match-management", "architecture", "api-contract", "data-model"]
links:
  spec: specs/002-match-management/spec.md
  ticket: null
  adr: null
  pr: null
files:
 - specs/002-match-management/plan.md
 - specs/002-match-management/research.md
 - specs/002-match-management/data-model.md
 - specs/002-match-management/contracts/openapi.yaml
 - specs/002-match-management/quickstart.md
 - CLAUDE.md
tests:
 - none (plan/design-only change; contract/integration/unit tests to be authored during /sp.tasks + /sp.implement per TDD principle)
---

## Prompt

002-match-management

## Response snapshot

Ran `/sp.plan` for `002-match-management`. Loaded spec.md (7 user stories, 16 FRs, all
clarifications already resolved) and the ratified constitution (v1.0.0, 6 principles).

Filled Technical Context: backend Python 3.11 + FastAPI/SQLModel/Alembic/pytest reusing
the existing `backend/src/scoring_engine/` package unmodified; frontend TypeScript/Next.js
App Router/Tailwind; PostgreSQL (Neon Serverless prod, local Docker Postgres for dev/test).
Built a Constitution Check gate table — full PASS/N/A across all 6 principles, no
Complexity Tracking entries needed, re-confirmed after Phase 1 design.

Phase 0 (`research.md`) resolved 8 decisions since the spec itself had no remaining
NEEDS CLARIFICATION markers: (1) point-award idempotency via a client-generated
`client_request_id` unique-constrained per match on `ScoreEvent`, since the scoring-engine
itself has no request-identity concept; (2) undo idempotency via a small
`AppliedUndoRequest` marker table (undo removes rather than adds a `ScoreEvent` row, so the
same uniqueness trick doesn't directly apply); (3) SQLModel + Alembic per constitution;
(4) real local Postgres (Docker) for integration tests rather than SQLite-in-memory, to
satisfy SC-003's "real persistence, not mocks" in spirit and avoid masking Postgres-specific
behavior; (5) explicitly *no* WebSockets/polling despite the constitution allowing them,
because FR-016 forbids live push sync — fetch-on-load/fetch-after-action only；(6) API
layering (`api/`/`services/`/`models/`) matching 001's plan.md's anticipated structure;
(7) Vitest+RTL and Playwright for frontend testing; (8) plain REST/OpenAPI, no GraphQL.

Phase 1: `data-model.md` defines Match/Team/Player/Score/ScoreEvent tables plus the
`AppliedUndoRequest` idempotency marker, with an explicit "Rehydration" section describing
how the service layer reconstructs a `ScoringEngine` from stored events (using each
event's own `resulting_*` snapshot to avoid O(n) replay) so `Score` is only ever written by
copying an engine-produced `ScoreState` (Constitution Principle II). Documented the
3-state `Match.status` (ONGOING/PAUSED/COMPLETED) vs. the engine's 2-state status, since
`PAUSED` is a match-management-only concept. `contracts/openapi.yaml` defines the full
REST surface (create/list/get match, award point, undo, pause, resume, end) with 409s for
status-guard violations (FR-006, FR-009) and idempotent-retry semantics documented per
endpoint. `quickstart.md` gives a golden-path manual walkthrough (create → score → deuce →
reload → undo → tie-break → pause/resume → end) plus explicit edge-case checks for
idempotent retries, stale-client rejection, and validation errors.

Ran `update-agent-context.ps1 -AgentType claude`; this time it found the `## Active
Technologies` markers (added during 001's plan run) and correctly appended this feature's
stack line rather than silently no-op'ing.

## Outcome

- ✅ Impact: Full Phase 0/1 design complete for match management — architecture, data model (with engine-rehydration strategy), REST contract, and quickstart are ready for `/sp.tasks` to generate implementation tasks.
- 🧪 Tests: none yet — this command produces design artifacts only; TDD test authoring (contract tests before endpoints, integration tests against real Postgres before service logic) begins with `/sp.tasks` + `/sp.implement` per Constitution Principle I and VI.
- 📁 Files: specs/002-match-management/plan.md; specs/002-match-management/research.md; specs/002-match-management/data-model.md; specs/002-match-management/contracts/openapi.yaml; specs/002-match-management/quickstart.md; CLAUDE.md
- 🔁 Next prompts: /sp.tasks to generate the dependency-ordered task list from these artifacts; consider /sp.adr for the point/undo idempotency mechanism (client_request_id + AppliedUndoRequest marker table) since it's a load-bearing, cross-cutting persistence-layer decision with real alternatives considered.
- 🧠 Reflection: The two idempotency mechanisms (point-award via unique constraint, undo via a separate marker table) are asymmetric because undo *removes* rather than *adds* a ScoreEvent row — worth flagging as an ADR candidate before implementation locks it in, since a simpler symmetric design might exist and is worth a deliberate look rather than defaulting to what fell out of the data model first.

## Evaluation notes (flywheel)

- Failure modes observed: none this run — the CLAUDE.md marker gap identified during 001's plan run was already fixed, so `update-agent-context.ps1` worked correctly on the first try.
- Graders run and results (PASS/FAIL): Constitution Check gate — PASS (all 6 principles, pre- and post-Phase-1-design); Phase 0 gate — PASS (no NEEDS CLARIFICATION markers remained in spec.md).
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): Surface the point-award vs. undo idempotency asymmetry as a concrete ADR prompt at the start of /sp.tasks (rather than waiting for user-initiated /sp.adr), since it's the kind of decision the constitution's Governance section says should be captured before implementation begins.
