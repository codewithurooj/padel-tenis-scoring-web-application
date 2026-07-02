# Phase 1 Data Model: Scoring Engine

**Feature**: 001-scoring-engine | **Date**: 2026-07-02

All types are in-memory, pure-Python (`dataclasses` + `Enum`), scoped to
`backend/src/scoring_engine/models.py`. None of these are persisted or serialized in this
feature — that mapping (e.g., to a `score_events` DB table) is `002-match-management`'s
concern, per spec Assumptions ("persistence... belong to the consuming match-management
feature").

## Enums

### `Team`
- `A`, `B` — identifies which team a point/event applies to.

### `MatchType`
- `BEST_OF_1`, `BEST_OF_3` — sets required to win = 1 or 2 respectively (FR-017, FR-010).

### `MatchStatus`
- `ONGOING`, `COMPLETED` — set to `COMPLETED` the instant the winning condition is met
  (FR-010); once `COMPLETED`, `award_point` MUST be rejected (FR-011).

### `PointDisplay`
- `LOVE`, `FIFTEEN`, `THIRTY`, `FORTY` — non-tie-break point display values (FR-002).
  Deuce/Advantage are represented via the `ScoreState` fields below, not as a
  `PointDisplay` value, since they depend on *both* teams' point counts together.

## Entities

### `MatchConfig`

Immutable configuration fixed for the lifetime of a match (spec: Key Entities).

| Field | Type | Notes |
|---|---|---|
| `match_type` | `MatchType` | `BEST_OF_1` or `BEST_OF_3` (FR-017) |
| `tie_break_enabled` | `bool` | Whether 6-6 triggers tie-break (FR-005) or uncapped advantage play (FR-006) |

**Validation rules**: None beyond type — both fields are required at `ScoringEngine`
construction time; there is no partial/default config per spec (FR-017: "supplied before
scoring begins").

**Derived**: `sets_to_win` = `1` if `BEST_OF_1` else `2`.

### `ScoreState`

The current derived scoring state (spec: Key Entities). Always reconstructable by
replaying/snapshotting the event log from the start (Constitution Principle II).

| Field | Type | Notes |
|---|---|---|
| `points_a`, `points_b` | `int` | Raw point counts. Interpretation depends on `is_tie_break`: normal mode → mapped through `PointDisplay`/Deuce/Advantage (FR-002); tie-break mode → numeric literal (FR-007). |
| `games_a`, `games_b` | `int` | Games won in the current set (FR-001). |
| `sets_a`, `sets_b` | `int` | Sets won in the match (FR-001). |
| `is_tie_break` | `bool` | Whether the current set is in tie-break mode (FR-005). |
| `status` | `MatchStatus` | `ONGOING` or `COMPLETED` (FR-010). |
| `winner` | `Team \| None` | Set only when `status == COMPLETED` (FR-010, acceptance scenarios US4). |

**Derived (computed, not stored)**:
- `display_points(team)` — normal mode: maps `points_*` → `PointDisplay`, or `"Deuce"` /
  `"Advantage A"` / `"Advantage B"` when both ≥ 3 and progression rules apply (FR-002,
  US1 AC3–AC5); tie-break mode: the raw integer (FR-007, US3 AC1).

**Validation / invariants** (enforced by `ScoringEngine`, never by direct field mutation
— FR-016):
- `points_*`, `games_*`, `sets_*` are always `>= 0`.
- `sets_a + sets_b <= 2 * sets_to_win - 1` while `status == ONGOING` (match ends exactly
  at the winning set, per US4).
- `is_tie_break` can only be `True` if `tie_break_enabled` and current set's games are
  `6-6` (FR-005); a set win always resets `is_tie_break` to `False` (FR-009).
- No point-awarding mutation may occur once `status == COMPLETED` (FR-011).

### `ScoreEvent`

An ordered, immutable record of one point-award action plus the resulting `ScoreState`
(spec: Key Entities; FR-012). The append-only sequence is the engine's source of truth.

| Field | Type | Notes |
|---|---|---|
| `sequence` | `int` | 0-based position in the log; used only for ordering/debugging. |
| `team` | `Team` | Which team was awarded the point. |
| `resulting_state` | `ScoreState` | Full derived state snapshot immediately after this event (enables O(1) undo — see [research.md](./research.md) Decision 1). |

**Validation rules**: `ScoreEvent`s are never mutated or removed except by `undo()`
popping the most recent one (FR-013); there is no update operation.

## Relationships

```text
MatchConfig (1) ──constructs──> ScoringEngine (1) ──produces/owns──> ScoreEvent[] (0..n, ordered)
                                                     └──exposes current──> ScoreState (1, derived = last event's
                                                                            resulting_state, or initial state
                                                                            if log is empty)
```

- `ScoringEngine` is 1:1 with a single match and a single `MatchConfig` (spec Assumptions:
  "single-match scoped").
- `ScoreState` has no independent identity/storage — it only ever exists as the initial
  state or as a `ScoreEvent.resulting_state` snapshot.

## State Transitions

State transitions are driven exclusively by `award_point(team)` and `undo()` — no other
mutation path exists (FR-016).

```text
[initial state: Love-Love, 0-0 games, 0-0 sets, is_tie_break=False, ONGOING]
        │ award_point(team)
        ▼
  ┌─────────────────┐  points reach 40/40 both  ┌────────────────┐
  │ Normal point     │ ─────────────────────────>│ Deuce/Advantage │
  │ progression      │<───────────────────────── │ loop            │
  │ (Love→15→30→40)  │   opponent evens score     └────────────────┘
  └─────────────────┘
        │ team reaches 40 + 2pt lead (or wins from Advantage)
        ▼
  game won for team → games_+1, points reset 0-0
        │
        ├─ games < 6, or games ≥6 with <2 lead ─> continue normal games
        │
        ├─ games == 6-6 AND tie_break_enabled ──> is_tie_break = True (numeric points reset 0-0)
        │
        ├─ games == 6-6 AND NOT tie_break_enabled ─> continue normal games, uncapped (FR-006)
        │
        └─ games ≥6 with 2+ lead ──> set won for team → sets_+1, games reset 0-0, is_tie_break=False
                  │
                  ├─ sets_won < sets_to_win ──> next set begins (normal mode)
                  │
                  └─ sets_won == sets_to_win ──> status = COMPLETED, winner = team (FR-010)
                                                  (further award_point calls rejected — FR-011)

  [If is_tie_break]: numeric points increment; first to 7 with 2+ lead wins tie-break
                      → set won (as above), is_tie_break resets to False for next set (FR-009)

  undo(): pop last ScoreEvent; current state = new-last-event.resulting_state, or the
          initial state if the log is now empty (no-op if log was already empty — FR-015)
```
