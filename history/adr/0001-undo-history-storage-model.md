# ADR-0001: Undo/History Storage Model — Per-Event State Snapshots

> **Scope**: Document decision clusters, not individual technology choices. Group related decisions that work together (e.g., "Frontend Stack" not separate ADRs for framework, styling, deployment).

- **Status:** Accepted
- **Date:** 2026-07-02
- **Feature:** 001-scoring-engine
- **Context:** The scoring engine must support undoing the most recently recorded scoring
  action, repeatedly and consecutively (at least 20 in a row per SC-004), with the reverted
  state being byte-for-byte identical to what existed immediately before the undone event —
  including across game/set/tie-break boundaries and deuce/advantage loops (spec FR-013–
  FR-015, Edge Cases). Constitution Principle II requires every score change to be logged as
  an immutable `score_event` and reconstructable from an auditable, append-only history
  rather than ad-hoc edits, and explicitly names "how undo/history is stored" as an
  architecturally significant decision requiring an ADR before implementation.

<!-- Significance checklist (ALL must be true to justify this ADR)
     1) Impact: Long-term consequence for architecture/platform/security?
     2) Alternatives: Multiple viable options considered with tradeoffs?
     3) Scope: Cross-cutting concern (not an isolated detail)?
     If any are false, prefer capturing as a PHR note instead of an ADR. -->

## Decision

- **Event log shape**: Each `ScoreEvent` stores the team the point was awarded to, its
  sequence position, and a full immutable snapshot of the derived `ScoreState`
  *immediately after* that event was applied (already required by spec FR-012: an event
  captures "the action and its resulting derived state").
- **Undo mechanism**: `ScoringEngine.undo()` pops the most recent `ScoreEvent` off the
  log. Current state becomes the `resulting_state` snapshot of the new last event, or the
  engine's fixed initial state (Love-Love, 0-0, 0-0, ongoing) if the log is now empty.
- **No inverse/decrement logic**: There is no "undo function" that walks scoring rules
  backwards (e.g., decrementing points and re-deriving deuce/advantage/game/set state in
  reverse). Undo is purely "restore the previous snapshot," never a computed reversal.
- **No replay-from-zero on undo**: Undo does not reconstruct state by replaying events
  `0..n-1` through the forward scoring logic on every call; it reads the already-stored
  snapshot on the new last event directly.
- **Scope boundary**: This ADR covers the in-memory event log and snapshot model inside
  `001-scoring-engine` only. How `002-match-management` persists `ScoreEvent`/`ScoreState`
  to a database, and whether it stores every snapshot or something more compact, is a
  separate decision for that feature and is not decided here.

## Consequences

### Positive

- **O(1) undo, independent of history length**: Each undo is a pop + snapshot-read, not a
  loop over the event log, so repeated/consecutive undo (SC-004: 20+ in a row) has no
  accumulating cost or compounding-error risk.
- **Structurally correct across boundaries**: Because the snapshot already reflects the
  fully-resolved state (including deuce/advantage, tie-break numeric points, game/set
  counts, and match status) at that point in history, undoing a point that crossed a
  game/set/tie-break boundary is automatically correct — there is no special-case
  "boundary-crossing undo" code path to get wrong (spec Edge Cases: "Undo that crosses a
  boundary").
- **No inverse-logic bugs**: Avoids writing and maintaining a second, backwards
  implementation of the scoring rules (deuce/advantage/tie-break/game/set transitions),
  which the constitution's Principle I rationale specifically flags as complex and
  regression-prone.
- **Directly satisfies Principle II**: State is always reconstructable from the immutable,
  append-only event log — undo never mutates a `ScoreState` in place, it only changes
  which event's snapshot is "current."

### Negative

- **Memory cost scales with match length**: Storing a full `ScoreState` snapshot per event
  (rather than a smaller delta) means memory usage grows linearly with the number of points
  played in a match. Accepted because a single match's event count (typically well under a
  few hundred points) is negligible for an in-memory, single-match-scoped engine (spec
  Assumptions), and Principle III (Simplicity) favors this over a premature optimization.
- **Redundant snapshot data**: Consecutive snapshots differ by very little (usually one
  point/game/set field), so this is not a storage-efficient representation. If
  `002-match-management` later persists every event to a database, it may need its own
  compaction/storage strategy — explicitly deferred to that feature rather than solved here.
- **Undo is limited to "one action back" semantics only**: This model supports undoing the
  most recent event repeatedly (as required), but does not by itself support features like
  "jump to arbitrary point in history" beyond linear pop — not currently required, but a
  future requirement in that direction would need re-evaluation of this ADR.

## Alternatives Considered

- **Alternative A — Replay from event 0 on every undo**: Rebuild `ScoreState` by feeding
  events `0..n-1` back through the forward `award_point` logic after each undo, instead of
  storing a snapshot. Correct by construction (reuses forward logic, no inverse needed), but
  O(n) per undo — with 20+ consecutive undos each replaying more of the log, this is
  unnecessary algorithmic complexity for a single-match-scoped engine with no performance
  requirement to justify it. Rejected in favor of the O(1) snapshot approach; also spec
  FR-012 already mandates storing "resulting derived state" per event, making snapshots the
  more direct fit.
- **Alternative B — Reverse/decrement logic**: Implement an explicit inverse of the scoring
  rules (subtract a point, detect and undo game-win/set-win/tie-break transitions
  backwards). Rejected — this doubles the surface area of scoring logic that must be tested
  and kept in sync with the forward rules (violates Principle III), and is exactly the kind
  of "regression easy to introduce without a safety net" complexity Principle I's rationale
  warns about (deuce loops and tie-break/set boundaries are the hardest cases to invert
  correctly).
- **Alternative C — Store only deltas (per-event diff) instead of full snapshots**: Would
  reduce memory footprint, but reintroduces a "replay/reduce deltas to get current state"
  step on every undo (or requires maintaining a separate running-state cache kept in sync
  with the deltas), reintroducing complexity Alternative A already showed was unnecessary at
  this scale. Rejected for the same simplicity/no-current-need reasoning as Alternative A;
  may be revisited if `002-match-management`'s persistence layer has a real storage
  constraint that motivates it.

## References

- Feature Spec: specs/001-scoring-engine/spec.md (FR-012–FR-015, Edge Cases, SC-004)
- Implementation Plan: specs/001-scoring-engine/plan.md (Constitution Check — Principle II row)
- Research: specs/001-scoring-engine/research.md (Decision 1)
- Data Model: specs/001-scoring-engine/data-model.md (`ScoreEvent`, State Transitions — `undo()`)
- Related ADRs: none yet (first ADR in this repository)
- Evaluator Evidence: history/prompts/001-scoring-engine/0005-scoring-engine-plan.plan.prompt.md
