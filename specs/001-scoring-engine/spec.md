# Feature Specification: Scoring Engine

**Feature Branch**: `001-scoring-engine`
**Created**: 2026-07-01
**Status**: Draft
**Input**: User description: "Build the core padel match scoring logic: a pure state machine that tracks points, games, sets, and match winner using tennis-style scoring rules, with full undo support. This feature has no UI — it is the engine that the match-management feature's Live Scoring screen will call."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Point-by-point scoring with Deuce/Advantage (Priority: P1)

As a match organizer, when I award a point to a team, the system automatically recalculates that team's point display (Love/15/30/40), detects Deuce/Advantage when applicable, and detects when a game is won (first to 4 points equivalent, win by 2), so I never have to do scoring math myself.

**Why this priority**: This is the foundational scoring behavior. Every other rule (sets, tie-break, match win, undo) builds on correct point-by-point and game-win logic. Without it there is no usable engine at all.

**Independent Test**: Feed a sequence of point-awarded events into the engine and assert the resulting point/game state at each step, including a full deuce → advantage → deuce → advantage → game-won loop.

**Acceptance Scenarios**:

1. **Given** a new game at Love-Love, **When** Team A is awarded a point, **Then** Team A's display shows 15 and Team B's remains Love.
2. **Given** a score of 40-30, **When** the leading team (40) wins the next point, **Then** the game is won for that team and games/points reset for the next game.
3. **Given** a score of 40-40, **When** either team wins a point, **Then** the state becomes Advantage for that team.
4. **Given** Advantage for Team A, **When** Team B wins the next point, **Then** the state returns to Deuce (40-40).
5. **Given** Advantage for Team A, **When** Team A wins the next point, **Then** the game is won for Team A.
6. **Given** repeated Deuce → Advantage → Deuce cycles occurring multiple times in the same game, **When** a team finally wins two consecutive points from Deuce, **Then** the game is correctly awarded to that team with no state corruption.

---

### User Story 2 - Game-to-set progression and tie-break trigger (Priority: P1)

As a match organizer, when a team wins enough games, the system detects the set is won (first to 6 games, win by 2) and increments that team's set count, resetting games for the next set. If games reach 6-6, the system switches into tie-break mode instead of continuing normal games (when tie-break is enabled for the match).

**Why this priority**: Set-level progression is required for any match to reach a conclusion; without it the engine can only ever track a single game.

**Independent Test**: Drive the engine through game-win events to 6-4 (set won) and separately to 6-6 (tie-break triggered), asserting state after each.

**Acceptance Scenarios**:

1. **Given** a game score of 5-4 in games, **When** the leading team wins the next game, **Then** that team's set count increments by 1 and games reset to 0-0 for both teams.
2. **Given** a game score of 5-5, **When** either team wins the next game (6-5), **Then** the set is NOT yet won and play continues.
3. **Given** a game score of 6-6, **When** tie-break is enabled for the match, **Then** the engine switches into tie-break mode instead of playing another normal game.
4. **Given** a game score of 6-6, **When** tie-break is disabled for the match, **Then** normal games continue (no cap) until one team leads by 2 games, at which point the set is won.

---

### User Story 3 - Tie-break scoring (Priority: P1)

As a match organizer, during a tie-break, points are counted numerically (1, 2, 3...) instead of Love/15/30/40, first to 7 points and win by 2, and winning the tie-break wins the set (and resets to normal scoring for the next set, if any).

**Why this priority**: Tie-break is a mandatory rule for any match configured with tie-breaks enabled (the common case) and has fundamentally different point-counting logic from normal games, so it must be independently correct.

**Independent Test**: Drive a tie-break to 7-5 (won) and to 8-6 after a 6-6/7-7/8-8 extension, asserting correct win-by-2 behavior.

**Acceptance Scenarios**:

1. **Given** a tie-break in progress at 0-0, **When** a team is awarded a point, **Then** that team's tie-break point count shows as the numeral 1 (not "15").
2. **Given** a tie-break score of 6-5, **When** the leading team wins the next point, **Then** the tie-break, the set, and the game count for that set are won by that team (7-5).
3. **Given** a tie-break score of 6-6, **When** either team wins the next point, **Then** the tie-break is NOT yet won and continues (7-6).
4. **Given** a tie-break score of 8-8, **When** one team wins two points in a row, **Then** the tie-break is won at 10-8 (or the first point at which a 2-point lead is reached).
5. **Given** a tie-break is won, **When** the set concludes, **Then** the next set (if the match continues) starts in normal (non-tie-break) scoring mode with points and games reset.

---

### User Story 4 - Match completion and lockout (Priority: P1)

As a match organizer, when a team wins the required number of sets (configurable: best of 1 or best of 3), the match ends and no further points can be recorded.

**Why this priority**: Without a definitive match-end and lockout, the engine could allow scoring to continue indefinitely past a decided match, corrupting the final result.

**Independent Test**: Complete a best-of-3 match 2-1 in sets and assert the engine rejects further point-award actions once match status is "completed".

**Acceptance Scenarios**:

1. **Given** a best-of-1 match, **When** a team wins its first set, **Then** the match status becomes "completed" and that team is recorded as the match winner.
2. **Given** a best-of-3 match with one set won by each team, **When** a team wins the third (deciding) set, **Then** the match status becomes "completed" and that team is recorded as the match winner.
3. **Given** a match with status "completed", **When** a point-award action is attempted for either team, **Then** the engine rejects the action and the score state does not change.

---

### User Story 5 - Undo last scoring action (Priority: P2)

As a match organizer, I can undo my last scoring action (point, game win, set win, or tie-break event) and the engine reverts to the exact prior state, however many times in a row, based on an ordered event log rather than simple decrement.

**Why this priority**: Undo is essential for real-world usability (mis-taps during live play are inevitable) but the match is still fully usable and correct without it, so it is prioritized below the core scoring rules.

**Independent Test**: Record a sequence of 10+ mixed events (including at least one game win, one deuce loop, and one tie-break point), undo 5 in a row, and assert state matches what it was 5 events back.

**Acceptance Scenarios**:

1. **Given** an ordered log of scoring events, **When** an undo action is requested, **Then** the engine reverts every part of the derived state (points, games, sets, tie-break mode, match status) to exactly what it was immediately before the most recent event.
2. **Given** an empty event log (no scoring actions yet), **When** an undo action is requested, **Then** the engine performs no state change and does not error.
3. **Given** a scoring action that just won a game (crossing a game boundary), **When** that action is undone, **Then** the game count decrements back and the point score (including any Deuce/Advantage state) is restored exactly as it was before that point.
4. **Given** an in-progress tie-break, **When** an undo action is requested, **Then** the numeric tie-break point count is reverted (not tennis-style Love/15/30/40 logic).
5. **Given** 20 consecutive undo requests issued back-to-back on a sufficiently long event log, **When** each undo is applied in turn, **Then** the state after each undo exactly matches the state that existed immediately after the corresponding earlier event, with no corruption.

---

### Edge Cases

- Deuce reached multiple times in the same game (repeated Deuce/Advantage loops) before a winner is decided — engine must remain correct through arbitrarily many cycles.
- Undo requested when there is no prior event — no-op, must not raise an error or leave the engine in an invalid state.
- Undo requested in the middle of a tie-break — must revert numeric tie-break points, not tennis-style points.
- Undo that crosses a boundary (e.g., undoing the point that just won a game) — must revert both the game count AND restore the exact prior point score, including Deuce/Advantage state if applicable.
- Point awarded after match status is already "completed" — must be rejected without altering state.
- Games reach 6-6 with tie-break disabled — play continues as an uncapped advantage set until one team leads by 2 games (see Assumptions).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST track points, games, and sets per team independently for each team in a match.
- **FR-002**: System MUST apply tennis-style point progression (Love/15/30/40) with Deuce and Advantage states whenever the match is not in tie-break mode.
- **FR-003**: System MUST detect a game win when a team has reached at least 4 points-equivalent (40) and holds a 2-point lead over the opposing team, in normal (non-tie-break) scoring mode.
- **FR-004**: System MUST detect a set win when a team has won at least 6 games and holds a 2-game lead over the opposing team.
- **FR-005**: System MUST automatically enter tie-break mode when games reach 6-6 in a set, only if tie-break is enabled in the match configuration.
- **FR-006**: When tie-break is disabled and games reach 6-6, the system MUST continue normal games with no upper cap until one team achieves a 2-game lead, at which point the set is won (advantage set).
- **FR-007**: System MUST apply numeric point progression (1, 2, 3, …) in tie-break mode instead of Love/15/30/40.
- **FR-008**: System MUST detect a tie-break win — and therefore the set win — when a team has reached at least 7 points and holds a 2-point lead over the opposing team.
- **FR-009**: System MUST reset points and games (and exit tie-break mode) at the start of each new set following a set win.
- **FR-010**: System MUST detect a match win when a team reaches the number of sets required by the match configuration (1 for best-of-1, 2 for best-of-3), and MUST set match status to "completed" at that point.
- **FR-011**: System MUST reject any point-award action once the match status is "completed", leaving the existing score state unchanged.
- **FR-012**: System MUST record every scoring action (point award) as an ordered, immutable event capturing the action and its resulting derived state.
- **FR-013**: System MUST support undoing the most recently recorded event, restoring all derived state (points, games, sets, tie-break mode, match status) to its exact value immediately prior to that event.
- **FR-014**: System MUST support repeated, consecutive undo operations, each reverting one additional prior event in sequence, for as many events as exist in the log.
- **FR-015**: System MUST treat an undo request against an empty event log as a no-op that neither errors nor changes state.
- **FR-016**: System MUST NOT expose any way to directly mutate points, games, sets, tie-break mode, or match status other than through the point-award action and the undo action.
- **FR-017**: System MUST support match configuration for best-of-1 or best-of-3 sets, and for tie-break enabled or disabled, supplied before scoring begins.

### Key Entities

- **MatchConfig**: The configuration a match is set up with before scoring begins — match type (best-of-1 or best-of-3 sets) and whether tie-break is enabled. Fixed for the lifetime of a match.
- **ScoreState**: The current derived scoring state of a match — points, games, and sets per team; whether the match is currently in tie-break mode; and match status (ongoing or completed). Always fully derivable by replaying the event log from the start.
- **ScoreEvent**: An ordered, immutable record of a single scoring action (a point awarded to one team) together with the resulting derived state at that point. The append-only sequence of ScoreEvents is the source of truth used to reconstruct state and to support undo.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every scoring rule described in project-requirements.md section 9 (Point/Game/Set/Match win logic) is covered by at least one passing automated test before implementation is considered done.
- **SC-002**: 100% of the edge cases listed above have a corresponding test case.
- **SC-003**: The engine has zero dependency on any UI or transport layer — it can be exercised entirely through pure function calls / an in-memory interface.
- **SC-004**: Undo is correct for at least 20 consecutive undo operations in a single test scenario without state corruption.

## Assumptions

- **6-6 with tie-break disabled**: Per organizer decision, play continues as an uncapped "advantage set" — normal games keep being played past 6-6 with no maximum game count, until one team achieves a 2-game lead and wins the set.
- Only one scoring action type exists at the engine level: "point awarded to a team." Game wins, set wins, tie-break entry/exit, and match completion are all derived automatically from point-award events rather than being separate actions an organizer triggers directly.
- The engine is single-match scoped: it manages the state and event log for one match at a time and has no concept of multiple concurrent matches, persistence, or networking — those concerns belong to the consuming match-management feature.
- "Undo" always undoes exactly one ScoreEvent (one point-award action) per invocation, regardless of whether that event also triggered a game, set, tie-break transition, or match completion as a side effect.
