# Implementation Plan: Spectator Viewing, Singles Match Support & Final Score Breakdown

**Branch**: `003-spectator-singles-scores` | **Date**: 2026-07-05 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/003-spectator-singles-scores/spec.md`

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Add three additive capabilities on top of the completed `002-match-management` feature,
reusing its Match/Team/Player/Score/ScoreEvent data model and `scoring_engine` unmodified:
(1) a read-only spectator page (new frontend route, same existing `GET /matches/{matchId}`
endpoint, client-side polling — no WebSockets, no new backend endpoint); (2) singles (1
player/team) support by relaxing the existing `CreateMatchRequest` player-array bounds from
exactly-2 to 1-or-2 (no new Match column — team size is inferred entirely from how many
`Player` rows exist, since that cardinality was already service-layer-enforced, not a DB
constraint); (3) a final per-set score breakdown for completed matches, derived on read from
the existing ordered `ScoreEvent` log by a new pure function added to `scoring_engine`
(`set_history.py`), not stored. **Zero Alembic migrations required.**

## Technical Context

**Language/Version**: Backend: Python 3.11 (unchanged). Frontend: TypeScript 5.x (Next.js 14+ App Router) (unchanged)
**Primary Dependencies**: No new dependencies. Backend: reuses FastAPI, SQLModel, pytest, and `backend/src/scoring_engine/` (extended with one new pure module, not modified). Frontend: reuses Next.js/React/Tailwind; spectator polling uses the existing `fetch`-based `api-client.ts` on a `setInterval`; copy-link uses the browser's native Clipboard API — no new npm packages.
**Storage**: PostgreSQL, unchanged. No new tables, no new columns, no Alembic migration (see research.md #3) — the set-by-set breakdown is derived on read from the existing `ScoreEvent` log, and singles/doubles cardinality was never a DB-level constraint.
**Testing**: Backend: pytest — new unit tests for `set_history.py` (Principle I, since it's scoring-domain derivation logic), contract tests for the relaxed `CreateMatchRequest`, integration tests for singles match creation/display and set-breakdown derivation against real Postgres. Frontend: Playwright e2e for the spectator view (two browser contexts: organizer scores, spectator's already-open tab picks it up without reload).
**Target Platform**: Web — Vercel (frontend), Render (backend) (unchanged)
**Project Type**: Web application (frontend + backend) — same as 002
**Performance Goals**: A spectator's already-open view reflects a new point/pause/resume/end within ~5s without manual reload (spec SC-002); polling interval chosen accordingly (research.md #1). No change to existing point-award round-trip performance.
**Constraints**: Spectator view MUST NOT expose any mutating control under any match status (FR-002); MUST require no sign-in (FR-003); polling MUST hit only the existing, already-public `GET /matches/{matchId}` endpoint (no new endpoint, no auth to add); team size (singles/doubles) MUST NOT affect scoring rules (FR-011); final score breakdown MUST be derived, never a second source of truth that can drift from the `ScoreEvent` log.
**Scale/Scope**: Same casual/friendly-match scale as 002 — a handful of spectators per match, not high-concurrency; polling (not push infrastructure) is sized for this scale (research.md #1). 3 user stories (P1 spectator view, P2 singles support, P3 final score breakdown) touching 1 new frontend route, 1 new backend pure module, and small edits to existing components/schemas.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Applies to this feature? | Gate status |
|---|---|---|
| I. Test-First Development (NON-NEGOTIABLE) | Yes — `set_history.py`'s set-breakdown derivation is scoring-domain logic (tie-break notation, set boundaries) even though read-only | PASS (planned): `/sp.tasks` MUST sequence failing unit tests for `set_history.py` (straight sets, tie-break sets, in-progress trailing set excluded, singles/doubles indifference) before implementation |
| II. Programmatic Score Integrity | Yes | PASS (by design): spectator view only ever calls `GET` (read-only, never mutates); `set_history.py` reads the existing immutable `ScoreEvent` log and produces a derived, non-persisted view — no new write path to `Score` or any table |
| III. Simplicity / No Over-Engineering (NON-NEGOTIABLE) | Yes | PASS: no WebSockets despite being constitution-allowed (research.md #1 — polling chosen instead); no new Match/Team/Player column and no Alembic migration (research.md #3); no new backend endpoint for spectator viewing (reuses `GET /matches/{matchId}`); no new stored `set_scores` field (derived on read, research.md #4) |
| IV. Approved Technology Stack | Yes | PASS: stays entirely within Next.js/TypeScript/Tailwind + FastAPI/SQLModel/pytest + PostgreSQL; "polling" is one of the two options Principle IV already names for real-time/refresh-safe state, so no stack deviation — **but see Governance note below: the specific choice of polling-over-WebSockets is still an ADR-eligible decision** |
| V. Mobile-First, Zero-Friction UX | Yes — spectator view is a new mobile-usable surface | PASS (planned): spectator view has zero scoring controls, so the ≤2-tap requirement is vacuously satisfied (N/A — no taps to record anything); the view itself must still render correctly at mobile widths, verified the same way 002's T074 was |
| VI. Integration & Contract Testing | Yes | PASS (planned): `contracts/openapi.yaml` updated (relaxed `CreateMatchRequest`/`MatchDetail` player-array bounds, new `SetScore` schema) with contract tests for both singles and doubles; integration tests for set-breakdown derivation against real Postgres-persisted `ScoreEvent` rows (not mocks) |

No violations requiring Complexity Tracking justification — this feature is net-simpler than
a typical addition (zero migrations, zero new endpoints, one new pure module).

**Governance note (ADR-eligible, not yet created)**: Per the constitution's Governance section,
"how real-time sync works" is explicitly called out as requiring an ADR before implementation,
regardless of Principle IV already permitting polling. This plan selects polling
(research.md #1) over WebSockets; an ADR suggestion will be surfaced to the user after this
plan is reported, per the project's `/sp.adr` consent workflow — no ADR is auto-created.

**Post-Phase 1 re-check**: `research.md`, `data-model.md`, `contracts/openapi.yaml`, and
`quickstart.md` introduced no new dependency, storage engine, endpoint, or table beyond what
Technical Context already declared — confirmed zero Alembic migrations and zero new backend
routes across all four documents. The one new code artifact worth naming explicitly —
`backend/src/scoring_engine/set_history.py` — is a small, additive, pure derivation module
directly required by spec.md's FR-012/FR-014, not speculative infrastructure; it does not
change the gate table above. Full PASS/N/A retained after design.

## Project Structure

### Documentation (this feature)

```text
specs/003-spectator-singles-scores/
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output (/sp.plan command)
├── data-model.md        # Phase 1 output (/sp.plan command)
├── quickstart.md        # Phase 1 output (/sp.plan command)
├── contracts/
│   └── openapi.yaml     # Phase 1 output (/sp.plan command) — full current API contract
└── tasks.md             # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

### Source Code (repository root)

```text
backend/
├── src/
│   ├── scoring_engine/                # existing (001) — engine.py/models.py untouched
│   │   ├── __init__.py
│   │   ├── models.py
│   │   ├── engine.py
│   │   └── set_history.py             # NEW — pure fn: ScoreEvent log -> list[SetScore]
│   ├── models/                        # existing (002) — no schema changes, no migration
│   ├── services/
│   │   ├── match_service.py           # MODIFIED — relax player-count validation to 1-or-2;
│   │   │                              #   serialize_match_detail loads ScoreEvent log and
│   │   │                              #   attaches set_scores when status == COMPLETED
│   │   └── scoring_service.py         # unchanged
│   ├── api/
│   │   ├── schemas.py                 # MODIFIED — CreateMatchRequest/MatchDetail bounds,
│   │   │                              #   new SetScore schema
│   │   └── routers/matches.py         # unchanged (no new routes — reuses GET /matches/{id})
│   └── db.py                          # unchanged
├── alembic/versions/                  # NO new migration this feature
└── tests/
    ├── unit/
    │   └── test_set_history.py        # NEW — straight sets, tie-break sets, in-progress
    │                                   #   trailing set excluded, singles/doubles indifference
    ├── contract/
    │   └── test_create_match_singles_contract.py   # NEW
    └── integration/
        ├── test_create_singles_match.py             # NEW
        ├── test_singles_display_everywhere.py        # NEW
        └── test_final_score_breakdown.py             # NEW

frontend/
├── src/
│   ├── app/
│   │   └── matches/[matchId]/
│   │       ├── page.tsx               # MODIFIED — add "Copy spectator link" action
│   │       └── watch/page.tsx         # NEW — spectator route: polls GET /matches/{id},
│   │                                  #   renders LiveScoreboard + PausedBanner + final
│   │                                  #   score breakdown; never renders ScoringControls
│   ├── components/
│   │   ├── LiveScoreboard.tsx         # MODIFIED — players: string[] (was fixed 2-tuple);
│   │   │                              #   render final score breakdown when present
│   │   ├── CreateMatchForm.tsx        # MODIFIED — Singles/Doubles selector controlling
│   │   │                              #   1 vs 2 player-name inputs per team
│   │   └── CopySpectatorLinkButton.tsx  # NEW
│   │   # (MatchList.tsx: NO change — it only ever shows team names/status, never player
│   │   #   names, in either 002 or 003)
│   └── lib/
│       └── api-client.ts              # MODIFIED — player array types relaxed to string[],
│                                       #   MatchDetail gets set_scores field
└── tests/
    ├── unit/                          # Vitest — CreateMatchForm singles/doubles behavior
    └── e2e/
        └── spectator-view.spec.ts     # NEW — two browser contexts: organizer scores,
                                        #   spectator tab (already open, no reload) sees it
```

**Structure Decision**: Same Option 2 (Web application: frontend + backend) as 002 — this
feature adds no new top-level directories. It extends `backend/src/scoring_engine/` with one
new pure module (`set_history.py`, engine itself untouched), makes small validation/schema
edits in `backend/src/services/match_service.py` and `backend/src/api/schemas.py`, adds one
new frontend route (`frontend/src/app/matches/[matchId]/watch/page.tsx`), and edits existing
components for variable player-count display. No new backend router, no new Alembic
migration.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations — Constitution Check above is a full PASS/N/A. Table intentionally empty.
