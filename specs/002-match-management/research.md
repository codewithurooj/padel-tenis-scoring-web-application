# Research: Match Management

**Feature**: 002-match-management | **Date**: 2026-07-02

All unknowns below were resolved to keep the Technical Context free of
`NEEDS CLARIFICATION` markers before Phase 1 design.

## 1. Point-award idempotency / retry safety (FR-012)

- **Decision**: Each "Point Team A/B" tap generates a client-side UUID
  (`client_request_id`) that is sent with the point-award request. The backend
  stores this id on the resulting `score_event` row with a unique constraint on
  `(match_id, client_request_id)`. If a request is retried (same id, same match),
  the backend returns the already-persisted resulting state instead of calling
  `award_point` again.
- **Rationale**: The scoring-engine itself (001) has no concept of request
  identity — it just appends an event on every `award_point` call (contract:
  `scoring-engine-interface.md`). Idempotency must therefore live in this
  feature's persistence layer, not the engine. A unique constraint is the
  simplest mechanism that survives concurrent/duplicate retries without extra
  infrastructure (no distributed lock, no queue), consistent with Constitution
  Principle III (Simplicity).
- **Alternatives considered**:
  - *Sequence-number-based dedup (client sends "this is my Nth point")* — rejected,
    more client state to manage than a UUID and no benefit over a random id.
  - *Server-side debounce window (ignore repeats within N ms)* — rejected, timing-based
    dedup is not reliable for real network retries (could legitimately be seconds apart).
  - *No idempotency, rely on UI disabling the button during in-flight request* — rejected,
    does not protect against actual network-layer retries (spec Edge Cases explicitly
    calls this out).

## 2. Undo idempotency

- **Decision**: `undo` is naturally idempotent from the engine's perspective when
  driven by a `client_request_id` the same way: the endpoint records the
  `client_request_id` for the undo action's resulting event-log state in a small
  `applied_requests` marker (reuses the same `score_event`-adjacent uniqueness
  approach — see data-model.md) so a retried undo returns the same resulting state
  rather than double-undoing.
- **Rationale**: Same class of problem as point-award; same mechanism reused for
  consistency and to avoid a second bespoke idempotency design.
- **Alternatives considered**: Relying on the engine's own no-op-when-empty
  behavior — insufficient, because a retried undo when the log is *not* empty would
  incorrectly remove a second, unrelated event.

## 3. ORM & migrations

- **Decision**: SQLModel (per Constitution Principle IV) for models + Alembic for
  schema migrations.
- **Rationale**: SQLModel is the constitution-mandated ORM; Alembic is the
  de-facto standard migration tool for SQLModel/SQLAlchemy and integrates directly
  with SQLModel's `metadata`, requiring no extra abstraction.
- **Alternatives considered**: Hand-written SQL migrations — rejected, reinvents
  what Alembic already does reliably. Raw SQLAlchemy Core instead of SQLModel —
  rejected, contradicts Principle IV without an ADR-justified reason.

## 4. Test database strategy (SC-003: integration tests against real persistence, not mocks)

- **Decision**: A local/CI PostgreSQL instance (Docker Compose service
  `postgres:16` for local dev and CI) is used for backend integration tests.
  Each test function runs inside a transaction that is rolled back afterward
  (pytest fixture using SQLModel's `Session` bound to a connection + nested
  transaction), so tests stay isolated and fast without a real network call to
  Neon.
- **Rationale**: The constitution names Neon Serverless Postgres as the
  production database, but tests must not depend on network access to a hosted
  Neon branch to run in CI or offline. Running the same Postgres engine locally
  via Docker keeps SQL dialect parity (no SQLite substitution, which would risk
  masking Postgres-specific behavior) while remaining fast and hermetic.
- **Alternatives considered**:
  - *SQLite in-memory for tests* — rejected: violates SC-003's "real persistence
    layer, not mocks" intent in spirit (different engine, different constraint/type
    behavior) and Constitution Principle VI (integration tests should catch
    boundary bugs, which a different DB engine could hide or fabricate).
  - *Point tests directly at a hosted Neon branch* — rejected for routine test runs:
    adds network flakiness and latency to every test run; still available later as
    an optional pre-deploy smoke check, not the default suite.

## 5. Real-time / refresh-safe state (Constitution IV mentions WebSockets-or-polling; spec FR-016 forbids live push sync)

- **Decision**: No WebSockets, no polling loop. The frontend fetches current
  match state once on page load/mount and again after each successful local
  action (point, undo, pause, resume, end). That is the entire "sync" mechanism.
- **Rationale**: FR-016 explicitly scopes out real-time push sync for v1 ("manual
  reload only"). Building WebSocket infra the spec forbids using would violate
  Constitution Principle III (Simplicity / No Over-Engineering). The constitution's
  "WebSockets via FastAPI, or polling" clause is a ceiling on what's allowed if
  needed later, not a requirement now.
- **Alternatives considered**: Short-interval polling "for freshness" — rejected,
  spec explicitly says state from other sessions should only appear on manual
  reload (FR-016); polling would silently reintroduce the live-sync behavior the
  clarification session deliberately deferred to v2.

## 6. API layering / project structure

- **Decision**: FastAPI backend organized as `backend/src/api/` (routers),
  `backend/src/services/` (match/score orchestration calling into
  `scoring_engine`), `backend/src/models/` (SQLModel table models), reusing the
  existing `backend/src/scoring_engine/` package unmodified as a dependency.
  Frontend: Next.js App Router under `frontend/src/app/` with
  `frontend/src/components/` and `frontend/src/lib/` for the typed API client.
- **Rationale**: Matches Constitution Principle IV's approved stack and the
  "Option 2: Web application" structure already anticipated by 001's plan.md
  Structure Decision note ("`002-match-management` will later add
  `backend/src/api/`, `backend/src/services/`, and a `frontend/` tree").
- **Alternatives considered**: Colocating API routes directly on SQLModel table
  classes — rejected, mixes persistence and transport concerns and makes contract
  testing (Principle VI) harder to isolate.

## 7. Frontend testing

- **Decision**: Vitest + React Testing Library for component/unit tests;
  Playwright for the end-to-end flows that matter most (create match → score
  points → reload → undo → end match), run against the real backend + test DB
  from #4.
- **Rationale**: Standard, low-friction pairing for Next.js App Router projects;
  Playwright's ability to reload a real page mid-test directly exercises FR-007
  (resume live state after reload), which a component-level test cannot.
- **Alternatives considered**: Cypress — rejected, no material advantage over
  Playwright for this scope and Playwright has better multi-tab support, useful
  for the "stale client" edge case (FR-006).

## 8. Point-award / undo transport shape

- **Decision**: Plain REST/JSON over HTTPS (`POST /matches/{id}/points`,
  `POST /matches/{id}/undo`, etc.) documented as an OpenAPI contract generated by
  FastAPI. No GraphQL.
- **Rationale**: Constitution Principle IV lists FastAPI without mentioning
  GraphQL; REST is sufficient for the small, fixed set of actions in this feature
  and keeps the contract simple to test (Principle VI).
- **Alternatives considered**: GraphQL — rejected as unnecessary complexity for a
  fixed, small action set (Principle III).

## Resolved Technical Context

| Item | Resolution |
|---|---|
| Language/Version | Backend: Python 3.11. Frontend: TypeScript 5.x (Next.js 14+ App Router) |
| Primary Dependencies | Backend: FastAPI, SQLModel, Alembic, pytest, httpx (test client). Frontend: Next.js, React, Tailwind CSS |
| Storage | PostgreSQL — Neon Serverless (prod/staging), local Postgres via Docker Compose (dev/test) |
| Testing | Backend: pytest (unit + contract + integration, real Postgres). Frontend: Vitest + React Testing Library (unit/component), Playwright (e2e) |
| Target Platform | Web: Vercel (frontend), Render (backend) |
| Project Type | Web application (frontend + backend) |
| Performance Goals | Point-award round trip (tap → persisted → UI updated) well under 1s on a typical mobile connection; scoring-engine computation itself is sub-millisecond (per 001) |
| Constraints | ≤2 taps to record a point; mobile-first one-handed usable; state survives reload/backgrounding (FR-007); no real-time push sync (FR-016); no auth (FR-015); idempotent point/undo actions (FR-012) |
| Scale/Scope | Single shared organizer role, no accounts; casual/friendly-match scale (not high-concurrency); one active scorer per match in practice |
