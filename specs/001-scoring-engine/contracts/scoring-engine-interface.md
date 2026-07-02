# Contract: ScoringEngine Public Interface

**Feature**: 001-scoring-engine | **Date**: 2026-07-02

This feature has no HTTP/REST API (SC-003: zero dependency on UI or transport layer), so
there is no OpenAPI schema. Instead, this document is the contract: the public Python
interface that `002-match-management` (and its future FastAPI layer) integration-tests
against and wraps. Any change to these signatures/behaviors is a breaking change to that
downstream feature and should be treated with the same care as a REST contract change
(Constitution Principle VI).

Module: `backend.src.scoring_engine`

## `ScoringEngine`

```python
class ScoringEngine:
    def __init__(self, config: MatchConfig) -> None:
        """Create a new engine for one match. Initial state: Love-Love, 0-0 games,
        0-0 sets, is_tie_break=False, status=ONGOING. Event log starts empty."""

    def award_point(self, team: Team) -> ScoreState:
        """Award one point to `team` and derive the new state.

        - If status is COMPLETED, this is a no-op that MUST NOT change state or the
          event log, and MUST return the current (unchanged) ScoreState (FR-011).
        - Otherwise, appends exactly one ScoreEvent to the log and returns the
          resulting ScoreState (FR-012).
        Never raises for a completed match — rejection is silent/no-op per FR-011,
        not an exception, so callers (e.g., a future API layer) can decide how to
        surface it (e.g., HTTP 409) without engine-level exception handling.
        """

    def undo(self) -> ScoreState:
        """Revert the most recent ScoreEvent, restoring the prior derived state
        exactly (FR-013). If the event log is empty, this is a no-op that returns
        the current (initial) ScoreState unchanged (FR-015). Safe to call
        repeatedly / consecutively for as many events as exist (FR-014)."""

    @property
    def state(self) -> ScoreState:
        """Read-only access to the current derived state. There is no setter —
        state can only change via award_point/undo (FR-016)."""

    @property
    def events(self) -> tuple[ScoreEvent, ...]:
        """Read-only, ordered view of the immutable event log (FR-012). Returned
        as an immutable tuple so callers cannot mutate the log directly."""
```

## Preconditions / Postconditions Summary

| Method | Precondition | Postcondition |
|---|---|---|
| `award_point(team)` | `team` is a valid `Team` | If `status == ONGOING`: one new `ScoreEvent` appended; state reflects tennis/tie-break progression rules (FR-002–FR-010). If `status == COMPLETED`: no change (FR-011). |
| `undo()` | none | If `events` non-empty: last event popped; `state` == snapshot of new-last event (or initial state) (FR-013). If `events` empty: no-op (FR-015). |
| `state` (read) | none | Always a fully-derived, internally consistent `ScoreState` — never partially updated. |

## Explicitly NOT part of this contract

- No direct setters for `points_*`/`games_*`/`sets_*`/`status` (FR-016) — this is a
  deliberate omission, not an oversight.
- No persistence methods (`save`, `load`) — the engine is in-memory only; serialization
  of `ScoreEvent`/`ScoreState` to a database is `002-match-management`'s responsibility.
- No multi-match / concurrency handling — one `ScoringEngine` instance = one match
  (spec Assumptions).
