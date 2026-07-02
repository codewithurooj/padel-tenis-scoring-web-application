# Phase 0 Research: Scoring Engine

**Feature**: 001-scoring-engine | **Date**: 2026-07-02

## Status

No `NEEDS CLARIFICATION` markers remain in the Technical Context — the spec's
Assumptions section already resolved the one open ruling (6-6 with tie-break disabled →
uncapped advantage set). This document instead records the design decisions the plan
depends on, per the standard Decision / Rationale / Alternatives format, so they're
visible before Phase 1 modeling and implementation.

## Decision 1: Undo via per-event state snapshots, not replay

**Decision**: Each `ScoreEvent` stores the full derived `ScoreState` *after* that event was
applied (as FR-012 already requires: "capturing the action and its resulting derived
state"). `undo()` pops the last event off the log and sets current state to the snapshot
on the new last event (or the match's initial state if the log is now empty).

**Rationale**: O(1) per undo with no replay loop, trivially satisfies "20 consecutive
undos with no corruption" (SC-004) since each undo is an independent snapshot restore, not
a decrement calculation that could compound errors across deuce/tie-break boundaries. It
also makes the empty-log no-op case (FR-015) a single `if not events: return` check.

**Alternatives considered**:
- *Full replay from event 0 on every undo*: correct but O(n) per undo and unnecessary
  complexity — nothing in the spec requires replay, and snapshots are cheap for a
  single-match-scoped engine (spec Assumptions: no multi-match/persistence concerns here).
- *Reverse/decrement logic (subtract a point, re-derive game/set/deuce state backwards)*:
  rejected — inverting deuce/tie-break/set-boundary transitions is exactly the kind of
  "easy to introduce regressions without a safety net" logic Constitution Principle I
  warns about; snapshot-restore sidesteps needing an inverse function entirely.

## Decision 2: Plain immutable `dataclasses` + `Enum`, no Pydantic/ORM

**Decision**: Model `MatchConfig`, `ScoreState`, `ScoreEvent` as frozen `@dataclass`
types with `Enum` for `MatchStatus` and tie-break/point-display variants. No Pydantic,
no SQLModel, no ORM base classes in this feature.

**Rationale**: Constitution Principle III (Simplicity) and Principle IV (Approved Stack)
— Pydantic/SQLModel are for the API/persistence boundary, which belongs to
`002-match-management`, not this pure engine. Frozen dataclasses give structural
immutability for free, which directly supports Principle II (score state is never
mutated in place, only replaced via a new event).

**Alternatives considered**:
- *Pydantic `BaseModel`*: would pull a dependency into a feature explicitly scoped as
  "zero dependency on UI or transport layer" (SC-003) for no benefit — no HTTP
  (de)serialization happens here.
- *Plain mutable classes with setters*: rejected — would make it possible to mutate
  `ScoreState` outside `award_point`/`undo`, violating FR-016 and Principle II.

## Decision 3: Single `ScoringEngine` class as the only public entry point

**Decision**: One class, `ScoringEngine(config: MatchConfig)`, exposes exactly
`award_point(team) -> ScoreState`, `undo() -> ScoreState`, and a read-only `state`
property. Internals (event log, point-progression tables) are private.

**Rationale**: FR-016 requires no way to mutate points/games/sets/tie-break/status other
than the two defined actions; a single narrow class boundary is the simplest way to make
that structurally true rather than relying on caller discipline.

**Alternatives considered**:
- *Free functions operating on a `ScoreState` passed in/out*: would work, but makes the
  event log an external concern the caller could bypass or desync from state — the class
  keeps log and derived state co-located and always consistent.

## Decision 4: Testing — pytest, unit-only, table-driven for point/game/tie-break progression

**Decision**: Use `pytest` (Constitution Principle IV) with parametrized tests
(`pytest.mark.parametrize`) for the point-progression tables (Love/15/30/40/Deuce/Adv and
numeric tie-break) so every cell in project-requirements.md §9's logic table is an
explicit case, plus dedicated scenario tests for deuce-looping, 6-6 tie-break
trigger/skip, best-of-1/3 match completion + lockout, and the 20-consecutive-undo
scenario (SC-004).

**Rationale**: Directly satisfies SC-001 ("every scoring rule... covered by at least one
passing automated test") and SC-002 (100% edge-case coverage) with traceable,
one-rule-per-case tests rather than a few broad integration-style tests that would hide
which specific rule regressed.

**Alternatives considered**: Property-based testing (e.g., `hypothesis`) for the
point-progression state machine was considered for generating random event sequences and
checking invariants (e.g., "score is never negative", "undo(award_point(s)) == s"). Not
adopted as a *dependency* for v1 (Principle III: don't add a new test dependency without
current need), but the specific 20-consecutive-undo and deuce-loop scenarios in SC-002/
SC-004 are called out explicitly enough that hand-written parametrized cases fully cover
them without it.
