# Data Model: Spectator Viewing, Singles Match Support & Final Score Breakdown

**Feature**: 003-spectator-singles-scores | **Date**: 2026-07-05
**Source**: spec.md Key Entities, research.md #3-#4.

This feature introduces **no new tables and no Alembic migration**. It changes validation
rules on existing entities and adds one derived (non-persisted) read-time concept.

## Entity: Match (unchanged schema)

No new columns. `match_type`, `tie_break_enabled`, `status`, etc. remain exactly as defined in
002-match-management's data-model.md. Team size (singles vs. doubles) is **not** a `Match`
field — see Entity: Player below.

## Entity: Team (unchanged)

No changes.

## Entity: Player (relaxed cardinality rule)

| Field | Type | Constraints | Notes |
|---|---|---|---|
| `id` | UUID | PK | unchanged |
| `team_id` | UUID | FK → `Team.id`, required, `ON DELETE CASCADE` | unchanged |
| `player_name` | str | required, 1–50 chars | unchanged |

**Validation rule (changed)**: previously exactly 2 `Player` rows per `Team` (4 per `Match`);
now **1 or 2** `Player` rows per `Team`, with both teams in a match required to have the
*same* count (a match is either singles — 1 per team, 2 total — or doubles — 2 per team, 4
total — never mixed; spec.md Assumptions). Still enforced at the service layer in
`match_service.create_match`, not a DB-level `CHECK`, for the same reason as before (research
already established this in 002: the create-match transaction is the single write path, so
application-level enforcement is sufficient — Constitution Principle III). No migration
needed: this was never a DB constraint to begin with.

**Team size is derived, not stored**: any code that needs to know "is this singles or
doubles" computes it from `len(players)` for either team (they're always equal) — there is no
`Match.team_size` or similar column (research.md #3).

## Entity: Score, ScoreEvent, AppliedUndoRequest (unchanged)

No schema changes. These remain exactly as defined in 002-match-management's data-model.md.

## Derived (non-persisted) concept: SetScore

Not a table — a value computed on read by `backend/src/scoring_engine/set_history.py`'s
`derive_set_scores(events)` (research.md #4), attached to the `MatchDetail` API response as
`set_scores` only when `Match.status == COMPLETED`.

| Field | Type | Notes |
|---|---|---|
| `games_a` | int | winning-side-adjusted game count for this set (7 if this set was tie-break-decided, per research.md #4's display convention) |
| `games_b` | int | same, other side |
| `tie_break_loser_points` | int \| null | the losing side's final tie-break point count, only when this set was decided by a tie-break; `null` for a set won outright |

**Invariant**: `set_scores` is always fully re-derivable from the match's `ScoreEvent` log
alone; it is recomputed on every read of a completed match, never written to any table. This
keeps `ScoreEvent` the single source of truth for all score-related data (Constitution
Principle II) — there is no second place a set score could be persisted out of sync with the
event log.

**Cardinality**: `len(set_scores) == sets_a + sets_b` for a completed match (every set that
was actually played appears exactly once, in the order played); an in-progress trailing set
(if the match were paused/read mid-set, which can't happen for a COMPLETED match by
definition) never appears.

## Entity Relationship Summary (updated)

```text
Match (1) ──< Team (2, sides A/B) ──< Player (1 or 2 per team, symmetric across both teams)
Match (1) ── Score (1, denormalized live state) — unchanged
Match (1) ──< ScoreEvent (0..n, append-only log) — unchanged; now also the sole source for
                                                     derived, non-persisted SetScore entries
Match (1) ──< AppliedUndoRequest (0..n) — unchanged
```
