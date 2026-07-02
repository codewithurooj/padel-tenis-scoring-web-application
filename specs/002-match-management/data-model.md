# Data Model: Match Management

**Feature**: 002-match-management | **Date**: 2026-07-02
**Source**: spec.md Key Entities (FR-001–FR-003, FR-009, FR-011, FR-014), project-requirements.md
section 10, and research.md decisions #1–#3.

All tables live in PostgreSQL, defined as SQLModel table models, versioned with Alembic
migrations. None of these models compute scoring logic — `Score` is a denormalized mirror
of the scoring-engine's `ScoreState`, and every mutation to it is produced by calling the
`scoring_engine` package (Constitution Principle II).

## Entity: Match

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK, default `gen_random_uuid()` | |
| `match_name` | str \| null | optional, max 100 chars | per Assumptions: optional |
| `team_a_name` | str | required, 1–50 chars | |
| `team_b_name` | str | required, 1–50 chars | |
| `match_type` | enum(`BEST_OF_1`, `BEST_OF_3`) | required | maps 1:1 to scoring-engine's `MatchType` |
| `tie_break_enabled` | bool | required | maps 1:1 to scoring-engine's `MatchConfig.tie_break_enabled` |
| `status` | enum(`ONGOING`, `PAUSED`, `COMPLETED`) | required, default `ONGOING` | note: 3 values, vs. scoring-engine's 2 (`ONGOING`/`COMPLETED`) — `PAUSED` is a match-management-only concept the engine has no notion of (FR-011, FR-014) |
| `created_at` | timestamptz | required, server default `now()` | |

**Validation rules** (FR-004): `team_a_name`, `team_b_name`, and all 4 `Player.player_name`
values are required at creation; if any are missing/blank, reject the whole create request
with a 422 and no rows persisted (create Match + Teams + Players in one DB transaction).

**No per-user ownership field** (FR-015) — deliberately omitted, not deferred.

## Entity: Team

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `match_id` | UUID | FK → `Match.id`, required, `ON DELETE CASCADE` | |
| `team_name` | str | required | denormalized copy of `Match.team_a_name`/`team_b_name` for a normalized per-team join target (see Assumption below) |

**Assumption**: `project-requirements.md` §10 lists both a `Match.team_a_name`/`team_b_name`
pair and a separate `Team` table. This plan keeps both: `Match.team_a_name`/`team_b_name`
remain the source of truth for display and are copied into two `Team` rows at creation time
(`side` = A or B) so `Player` rows have a stable FK target. Exactly 2 `Team` rows exist per
`Match`, created atomically with it and never added/removed afterward.

| Field (addition) | Type | Constraints | Notes |
|---|---|---|---|
| `side` | enum(`A`, `B`) | required | which side of the match this team is — maps to scoring-engine's `Team` enum when calling `award_point`/reading state |

## Entity: Player

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `team_id` | UUID | FK → `Team.id`, required, `ON DELETE CASCADE` | |
| `player_name` | str | required, 1–50 chars | |

**Validation rule**: exactly 2 `Player` rows per `Team` (4 per `Match`), enforced at the
service layer during match creation (FR-003, FR-004) — not a DB-level `CHECK` (Postgres
can't cheaply enforce "exactly N child rows" declaratively; the create-match transaction is
the single write path that creates players, so application-level enforcement is sufficient
and simpler, per Constitution Principle III).

## Entity: Score

Denormalized mirror of the scoring-engine's `ScoreState`, kept for fast reads (spec Key
Entities) without replaying `ScoreEvent` history on every page load.

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `match_id` | UUID | PK, FK → `Match.id`, `ON DELETE CASCADE` | one-to-one with `Match` |
| `points_a` | int | required, default 0 | mirrors `ScoreState.points_a` |
| `points_b` | int | required, default 0 | mirrors `ScoreState.points_b` |
| `games_a` | int | required, default 0 | mirrors `ScoreState.games_a` |
| `games_b` | int | required, default 0 | mirrors `ScoreState.games_b` |
| `sets_a` | int | required, default 0 | mirrors `ScoreState.sets_a` |
| `sets_b` | int | required, default 0 | mirrors `ScoreState.sets_b` |
| `is_tie_break` | bool | required, default false | mirrors `ScoreState.is_tie_break` |
| `winner` | enum(`A`, `B`) \| null | nullable | mirrors `ScoreState.winner`; set only when engine reports `COMPLETED` |
| `updated_at` | timestamptz | required, server default `now()`, updated on every write | optimistic-concurrency / debugging aid |

**Invariant**: `Score` is never written directly by an endpoint handler; it is always
overwritten wholesale from the `ScoreState` returned by `ScoringEngine.award_point`/`undo`
after replaying that match's `ScoreEvent` log into a fresh engine instance (see "Rehydration"
below). This is what makes Principle II ("never directly editable") enforceable at the
persistence layer, not just by convention.

## Entity: ScoreEvent

Append-only, ordered log — the source of truth for undo and history (FR-002).

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | |
| `match_id` | UUID | FK → `Match.id`, required, `ON DELETE CASCADE` | |
| `sequence` | int | required | monotonically increasing per match, mirrors scoring-engine's `ScoreEvent.sequence` |
| `team` | enum(`A`, `B`) | required | which side scored, mirrors scoring-engine's `ScoreEvent.team` |
| `action_type` | enum(`POINT`) | required, default `POINT` | v1 only ever logs point-award events (undo *removes* a row, it does not add an "UNDO" event — see below); kept as an enum column, not a hardcoded literal, so pause/resume audit events can be added later without a migration if needed |
| `client_request_id` | UUID | required, unique together with `match_id` | idempotency key from research.md #1 |
| `resulting_points_a` / `_b`, `resulting_games_a` / `_b`, `resulting_sets_a` / `_b`, `resulting_is_tie_break` | int/int/bool | required | snapshot of `ScoreState` immediately after this event, mirrors scoring-engine's `ScoreEvent.resulting_state` — stored so `undo` can restore prior state by reading the new-last row without replaying from event 0 every time |
| `created_at` | timestamptz | required, server default `now()` | |

**Undo semantics** (FR-002, research.md #2): `undo` deletes the last `ScoreEvent` row for
the match (matching the engine's `events.pop()` behavior exactly) and overwrites `Score`
from the new-last row's `resulting_*` snapshot (or all-zero initial state if the log is now
empty). The `client_request_id` for the *undo action itself* is recorded in a small
`applied_undo_requests(match_id, client_request_id, resulting_sequence)` table (not on
`ScoreEvent`, since undo removes rather than adds a `ScoreEvent` row) so a retried undo
request is a no-op that returns the same result instead of double-undoing.

## Rehydration: engine ↔ persistence boundary

On every mutating request (point-award, undo), the service layer:
1. Loads all `ScoreEvent` rows for the match, ordered by `sequence`.
2. Constructs a fresh `ScoringEngine(MatchConfig(match.match_type, match.tie_break_enabled))`
   and replays events by calling `award_point(team)` once per row *only if* a full replay is
   needed — in practice, since every `ScoreEvent` already stores its own `resulting_state`
   snapshot, the current state is read directly from the last row (or initial state if empty)
   without replay, and only the *new* action is applied via one `award_point`/`undo` call
   against an engine whose internal `_events` list is reconstructed from the stored rows.
3. Persists the single new/removed `ScoreEvent` row and the overwritten `Score` row in one
   DB transaction.
4. Returns the resulting `ScoreState` (serialized) to the API layer.

This keeps the scoring-engine as the sole source of scoring truth (FR-005) while avoiding
O(n) engine replay cost per request as a match gets long.

## State Transitions

```text
Match.status:
  ONGOING --(pause)--> PAUSED
  PAUSED  --(resume)-> ONGOING
  ONGOING --(end, only if scoring-engine state.status == COMPLETED)--> COMPLETED
  PAUSED  --(end)--> not allowed (must resume first; end requires an engine win condition,
                                    and pause/resume never change score state)
  COMPLETED --> terminal, no further transitions
```

Point-award and undo are only accepted when `Match.status == ONGOING` (FR-006, FR-011); a
request against `PAUSED` or `COMPLETED` is rejected with 409 Conflict, not silently ignored,
so a stale client gets an explicit signal (Edge Cases).

## Entity Relationship Summary

```text
Match (1) ──< Team (2, sides A/B) ──< Player (2 per team, 4 per match)
Match (1) ── Score (1, denormalized live state)
Match (1) ──< ScoreEvent (0..n, append-only log)
Match (1) ──< AppliedUndoRequest (0..n, idempotency markers for undo)
```
