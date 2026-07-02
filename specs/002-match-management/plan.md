# Implementation Plan: Match Management

**Branch**: `002-match-management` | **Date**: 2026-07-02 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/002-match-management/spec.md`

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Build the match lifecycle and its two web surfaces (Next.js frontend, FastAPI backend) around
the existing `001-scoring-engine` package: create a match, run the Live Scoring screen (point
award, undo, pause/resume, end), and list ongoing/past matches on a Home screen. This feature
owns all persistence (`Match`, `Team`, `Player`, `Score`, `ScoreEvent`) and every mutating
endpoint delegates score computation to `ScoringEngine.award_point`/`undo` — it never
duplicates scoring arithmetic (FR-005). There is no authentication (FR-015) and no real-time
push sync (FR-016); state is fetched on load and after each local action only.

## Technical Context

**Language/Version**: Backend: Python 3.11. Frontend: TypeScript 5.x (Next.js 14+ App Router)
**Primary Dependencies**: Backend: FastAPI, SQLModel, Alembic, pytest, httpx (test client); reuses `backend/src/scoring_engine/` unmodified. Frontend: Next.js, React, Tailwind CSS
**Storage**: PostgreSQL — Neon Serverless (prod/staging); local Postgres via Docker Compose for dev/test (research.md #4)
**Testing**: Backend: pytest (unit + contract + integration against real local Postgres). Frontend: Vitest + React Testing Library (component/unit), Playwright (e2e)
**Target Platform**: Web — Vercel (frontend), Render (backend)
**Project Type**: Web application (frontend + backend)
**Performance Goals**: Point-award round trip (tap → persisted → UI updated) well under 1s on a typical mobile connection; no more than 2 taps to record a point (Principle V, FR-010)
**Constraints**: Mobile-first, one-handed usable; state survives reload/backgrounding (FR-007); no real-time push sync between tabs (FR-016); no auth/accounts (FR-015); point/undo actions must be safely retryable without corrupting state (FR-012); scoring math never duplicated outside `scoring_engine` (FR-005)
**Scale/Scope**: Single shared organizer role, no per-user data; casual/friendly-match scale, not high-concurrency; 7 user stories (P1×4, P2×2, P3×1) across 2 screens (Home, Live Scoring) plus a Create Match form

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Applies to this feature? | Gate status |
|---|---|---|
| I. Test-First Development (NON-NEGOTIABLE) | Yes — service-layer logic that orchestrates the engine and API/contract behavior | PASS (planned): `/sp.tasks` MUST sequence failing contract/integration tests before each endpoint's implementation; this feature adds no new scoring rules (those are 001's), so TDD focus here is on persistence, idempotency, and status-transition rules (FR-004, FR-006, FR-009, FR-011, FR-012) |
| II. Programmatic Score Integrity | Yes | PASS (by design): `Score` rows are only ever overwritten wholesale from a `ScoreState` returned by `ScoringEngine.award_point`/`undo` (data-model.md "Rehydration"); no endpoint accepts raw score values; every mutation logged as an immutable `ScoreEvent` |
| III. Simplicity / No Over-Engineering (NON-NEGOTIABLE) | Yes | PASS: no WebSockets/polling built despite being constitution-allowed, because FR-016 forbids live sync (research.md #5); no auth system beyond nothing (FR-015); no player stats/leaderboards/tournament/export touched |
| IV. Approved Technology Stack | Yes | PASS: Next.js/TypeScript/Tailwind + FastAPI/SQLModel/pytest + PostgreSQL(Neon) matches exactly; no deviation, no ADR needed |
| V. Mobile-First, Zero-Friction UX | Yes — this feature owns the Live Scoring screen | PASS (planned): ≤2 taps per point (FR-010), state-survives-reload (FR-007) are explicit functional requirements with acceptance scenarios and will have dedicated tests |
| VI. Integration & Contract Testing | Yes | PASS (planned): `contracts/openapi.yaml` is the contract every endpoint is tested against; state transitions crossing the scoring-engine boundary (point-award, undo) require integration tests against real Postgres (research.md #4), not mocks (SC-003) |

No violations requiring Complexity Tracking justification.

**Post-Phase 1 re-check**: `data-model.md`, `contracts/openapi.yaml`, and `quickstart.md`
introduced no new dependency, storage engine, or UI surface beyond what Technical Context
already declared. The one addition worth naming explicitly — an `AppliedUndoRequest` marker
table for undo idempotency (data-model.md, research.md #2) — is a small, single-purpose table
directly required by FR-012's retry-safety requirement, not speculative infrastructure; it
does not change the gate table above. Full PASS/N/A retained after design.

## Project Structure

### Documentation (this feature)

```text
specs/002-match-management/
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output (/sp.plan command)
├── data-model.md        # Phase 1 output (/sp.plan command)
├── quickstart.md        # Phase 1 output (/sp.plan command)
├── contracts/
│   └── openapi.yaml     # Phase 1 output (/sp.plan command)
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── scoring_engine/        # existing (001) — consumed unmodified, not duplicated
│   │   ├── __init__.py
│   │   ├── models.py
│   │   └── engine.py
│   ├── models/                 # NEW — SQLModel table models
│   │   ├── __init__.py
│   │   ├── match.py             # Match, MatchType, MatchStatus enums
│   │   ├── team.py              # Team
│   │   ├── player.py            # Player
│   │   ├── score.py             # Score (denormalized live state)
│   │   └── score_event.py       # ScoreEvent, AppliedUndoRequest
│   ├── services/                # NEW — orchestrates persistence + scoring_engine
│   │   ├── __init__.py
│   │   ├── match_service.py     # create_match, list_matches, get_match
│   │   └── scoring_service.py   # award_point, undo, pause, resume, end (engine rehydration)
│   ├── api/                     # NEW — FastAPI app + routers
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI() app, router registration
│   │   ├── deps.py              # DB session dependency
│   │   ├── schemas.py           # Pydantic request/response models (mirrors contracts/openapi.yaml)
│   │   └── routers/
│   │       └── matches.py       # all /matches* endpoints
│   └── db.py                    # engine/session factory
├── alembic/
│   ├── env.py
│   └── versions/                 # migrations for Match/Team/Player/Score/ScoreEvent/AppliedUndoRequest
├── tests/
│   ├── unit/
│   │   └── test_scoring_engine.py   # existing (001), untouched
│   ├── contract/
│   │   └── test_matches_api_contract.py   # validates responses against contracts/openapi.yaml shapes
│   └── integration/
│       ├── conftest.py            # real local Postgres fixture, per-test rollback (research.md #4)
│       ├── test_create_match.py
│       ├── test_point_award_and_undo.py
│       ├── test_reload_state_restoration.py
│       ├── test_pause_resume_end.py
│       └── test_idempotency.py
└── docker-compose.yml            # local Postgres service for dev/test

frontend/
├── src/
│   ├── app/
│   │   ├── page.tsx                       # Home screen (ongoing/past lists)
│   │   ├── matches/
│   │   │   ├── new/page.tsx               # Create Match screen
│   │   │   └── [matchId]/page.tsx         # Live Scoring screen
│   ├── components/
│   │   ├── CreateMatchForm.tsx
│   │   ├── LiveScoreboard.tsx
│   │   ├── ScoringControls.tsx            # Point A/B, Undo, Pause/Resume, End buttons
│   │   ├── PausedBanner.tsx
│   │   └── MatchList.tsx                  # shared by Home's ongoing/past sections
│   └── lib/
│       └── api-client.ts                  # typed fetch wrapper matching contracts/openapi.yaml
└── tests/
    ├── unit/                              # Vitest + React Testing Library
    │   ├── CreateMatchForm.test.tsx
    │   ├── LiveScoreboard.test.tsx
    │   └── ScoringControls.test.tsx
    └── e2e/                               # Playwright
        └── match-lifecycle.spec.ts        # mirrors quickstart.md golden path
```

**Structure Decision**: Option 2 (Web application: frontend + backend), as anticipated by
001's plan.md Structure Decision note. This feature adds `backend/src/models/`,
`backend/src/services/`, `backend/src/api/`, `backend/alembic/`, and the entire `frontend/`
tree; it imports `backend/src/scoring_engine/` as a dependency and does not modify it.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations — Constitution Check above is a full PASS/N/A. Table intentionally empty.
