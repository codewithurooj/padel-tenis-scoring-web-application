# Implementation Plan: Serve Indicator

**Branch**: `004-serve-indicator` | **Date**: 2026-07-08 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/004-serve-indicator/spec.md`

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Add a fully-derived (no manual override) serve indicator to the shared `LiveScoreboard` component so both the organizer's Live Scoring screen and the read-only Spectator view show the current server. The server is computed by a new pure function, `scoring_engine.serve.derive_current_server`, which replays a match's existing `ScoreEvent` log — exactly like the existing `set_history.derive_set_scores` — to determine cumulative games played and apply the singles alternation / doubles 4-player rotation / tie-break 1-then-2 rule. The result is resolved to a display-ready player name server-side and added as one new `server` field on the existing `ScoreState` API response, so no new endpoints, no new database tables, and undo correctness comes for free (the derivation always runs against whatever event log currently exists, truncated or not). One small schema addition is required: a `slot` column on `Player` to durably fix which player is a doubles team's "Player 1" vs "Player 2", since that ordering is not reliably preserved today (`Player.id` is a random UUID and the current read query has no `ORDER BY`).

## Technical Context

**Language/Version**: Python 3.11 (backend, unchanged); TypeScript 5.x / Next.js 14+ App Router (frontend, unchanged)
**Primary Dependencies**: FastAPI, SQLModel, Alembic, pytest, httpx (backend, unchanged — reuses `backend/src/scoring_engine/` plus one new pure module `serve.py`, same pattern as `set_history.py`); Next.js/React/Tailwind (frontend, unchanged — no new npm packages, reuses the existing `fetch`-based `api-client.ts` and the shared `LiveScoreboard` component)
**Storage**: PostgreSQL (Neon Serverless prod/staging; local Postgres via Docker Compose for dev/test) — one additive column (`Player.slot`) via one new Alembic migration; no new tables
**Testing**: pytest (backend: new `tests/unit/test_serve.py` covering every singles/doubles/tie-break rotation position plus undo, following `tests/unit/test_set_history.py`'s precedent; contract test extensions in `tests/contract/`; integration test extension for the API response shape); no new frontend test framework — existing manual/dev-server verification per `quickstart.md`
**Target Platform**: Web (mobile-first responsive), same as existing app
**Project Type**: Web application (frontend + backend), matching the existing repo structure
**Performance Goals**: No new performance budget — `derive_current_server` is an O(events) pure-Python replay over the same event log already replayed once per request for `derive_set_scores`/engine rehydration; negligible added cost at expected match-length event-log sizes (tens to low hundreds of points)
**Constraints**: Must not modify `scoring_engine/engine.py` or `scoring_engine/models.py` (purely additive, per Constitution Principle I — the engine's existing exhaustive test coverage must not need re-certification); no manual-override endpoint or field may exist anywhere (FR-004)
**Scale/Scope**: Single new backend module (`serve.py`), one schema column + migration, one API response field, one shared frontend component update (`LiveScoreboard.tsx`) — no new screens, no new endpoints

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **I. Test-First Development (NON-NEGOTIABLE)** — PASS. `derive_current_server` is pure business logic (points→games→sets→server) and will follow strict Red-Green-Refactor with exhaustive unit coverage (singles alternation, doubles 4-cycle, tie-break 1-then-2, undo across game/set/tie-break boundaries) before any API/UI wiring, matching how `set_history.py`/`engine.py` were built.
- **II. Programmatic Score Integrity** — PASS. No new mutation path is introduced; `server` is a read-only derived field with zero write endpoint, so it cannot be edited via UI, API, or otherwise — strictly stronger than the constitution's baseline requirement.
- **III. Simplicity / No Over-Engineering (NON-NEGOTIABLE)** — PASS. No new infrastructure; reuses the existing pure-module pattern, the existing shared scoreboard component, and the existing `MatchDetail` response shape. The one schema change (`Player.slot`) is the minimum needed to make an already-implicit ordering durable, not new scope.
- **IV. Approved Technology Stack** — PASS. No new technology introduced (Python/FastAPI/SQLModel/Alembic backend, Next.js/React/Tailwind frontend, all pre-approved).
- **V. Mobile-First, Zero-Friction UX** — PASS. Indicator is a passive display addition to the existing scoreboard; adds no taps, no extra screens, and (being server-derived and delivered on the same poll/response cycle) survives refresh exactly as the rest of the score does.
- **VI. Integration & Contract Testing** — PASS (planned). The `ScoreState` API contract change is documented in `contracts/score-state-delta.md` and will get contract-test coverage extending the existing `tests/contract/` suite; the `Player.slot` write/read path crossing the API→service→DB boundary gets integration-test coverage extending `tests/integration/`.

No violations requiring Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/004-serve-indicator/
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output (/sp.plan command)
├── data-model.md        # Phase 1 output (/sp.plan command)
├── quickstart.md        # Phase 1 output (/sp.plan command)
├── contracts/
│   └── score-state-delta.md  # Phase 1 output (/sp.plan command)
├── checklists/
│   └── requirements.md
└── tasks.md              # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)

Existing web application structure (Option 2), reused as-is — this feature adds files/fields within it, no new top-level directories:

```text
backend/
├── src/
│   ├── scoring_engine/
│   │   ├── engine.py            # unchanged
│   │   ├── models.py            # unchanged
│   │   ├── set_history.py       # unchanged (existing precedent)
│   │   └── serve.py             # NEW — derive_current_server(), ServerSlot
│   ├── models/
│   │   └── player.py            # MODIFIED — add `slot: int` column
│   ├── services/
│   │   └── match_service.py     # MODIFIED — write `slot` on create; order_by(slot) on read;
│   │                             #            resolve `server` in serialize_match_detail
│   ├── api/
│   │   └── schemas.py           # MODIFIED — ScoreStateSchema gains `server`; new ServerSchema
│   └── alembic/versions/
│       └── <new>_add_player_slot.py  # NEW migration
└── tests/
    ├── unit/
    │   └── test_serve.py        # NEW — mirrors test_set_history.py
    ├── contract/
    │   └── (extend existing award_point/create_match/undo contract tests)
    └── integration/
        └── (extend existing point_award/undo/create_match integration tests)

frontend/
├── src/
│   ├── lib/
│   │   └── api-client.ts        # MODIFIED — ScoreState type gains `server`
│   └── components/
│       └── LiveScoreboard.tsx   # MODIFIED — render serving indicator (shared by
│                                 #            organizer + spectator screens)
```

**Structure Decision**: Reuses the existing `backend/` (FastAPI/SQLModel) + `frontend/` (Next.js) web-application layout unchanged. No new services, no new top-level modules — this feature is entirely additive within the existing `scoring_engine`, `models`, `services`, `api`, and `components` directories, following the exact precedent set by the 003-spectator-singles-scores feature (`set_history.py` as a purely-additive derived module).

## Complexity Tracking

*No Constitution Check violations — table not needed.*
