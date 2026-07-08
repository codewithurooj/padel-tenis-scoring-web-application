# Feature Specification: Serve Indicator

**Feature Branch**: `004-serve-indicator`
**Created**: 2026-07-08
**Status**: Draft
**Input**: User description: "Feature: Serve Indicator — Add a serve indicator to the Live Scoring screen and Spectator view showing which player is currently serving. Singles serve alternates every game; doubles serve rotates through all 4 players in a fixed order (A1, B1, A2, B2, repeat); tie-break serve alternates every 2 points except the first point (1 point), continuing the same rotation order established during the set. No manual override — fully derived from game/point count. Undo must correctly roll back whose serve it is. Spectators see the same indicator, read-only."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organizer sees who is serving during live scoring (Priority: P1)

While running live scoring for a singles or doubles match, the organizer sees, at a glance, which player currently holds serve, without having to mentally track alternating turns (especially the 4-player doubles rotation).

**Why this priority**: This is the core value of the feature — it's the primary reason to build it. Without this, the organizer must track serve manually and can lose track, especially in doubles or during tie-breaks.

**Independent Test**: Start a new match (singles or doubles), advance the score through several points/games, and confirm the displayed server always matches the player whose turn it is per the serve rotation rules.

**Acceptance Scenarios**:

1. **Given** a new singles match with no points played, **When** the organizer opens the Live Scoring screen, **Then** Player A is shown as the current server (game 1).
2. **Given** a singles match where game 1 has just been won (by either player), **When** the organizer views the screen, **Then** Player B is shown as the current server for game 2.
3. **Given** a new doubles match with no points played, **When** the organizer opens the Live Scoring screen, **Then** Team A's first player is shown as the current server (game 1).
4. **Given** a doubles match at the start of game 3, **When** the organizer views the screen, **Then** Team A's second player is shown as the current server, per the fixed A1 → B1 → A2 → B2 rotation.
5. **Given** a set has reached 6-6 and a tie-break has started, **When** the first point of the tie-break is about to be played, **Then** the server shown is the player next in rotation, and after exactly 1 point is played, the server changes; every 2 points thereafter, the server changes again.
6. **Given** the organizer records a point that wins a game, **When** the game/score updates, **Then** the serve indicator updates to the new server automatically, with no separate action required.

---

### User Story 2 - Spectators see the same serve indicator (Priority: P2)

A spectator following the match on the read-only Spectator view sees the same serve indicator as the organizer, so they can follow who is about to serve without needing to be on the scoring device.

**Why this priority**: Extends the core value to the audience already served by the existing spectator view (003-spectator-singles-scores); depends on User Story 1's derivation logic being correct, so it is layered on top.

**Independent Test**: Open the Spectator view for an in-progress match in a separate session/browser and confirm the server shown matches what the organizer's Live Scoring screen shows at the same point in the match, updating on the existing spectator refresh cycle.

**Acceptance Scenarios**:

1. **Given** an organizer's Live Scoring screen shows Player/Team X as the current server, **When** a spectator opens the Spectator view for that same match, **Then** the spectator sees Player/Team X as the current server.
2. **Given** the organizer scores a point that changes the server, **When** the spectator view refreshes, **Then** it reflects the updated server without the spectator needing to take any action.
3. **Given** the spectator view, **When** a spectator looks for a way to change who is serving, **Then** no such control exists — the indicator is read-only.

---

### User Story 3 - Undo correctly restores the prior server (Priority: P3)

When the organizer undoes the last recorded point (or a game-ending point), the serve indicator immediately reflects whichever player should be serving at that restored point in the match, consistent with how the score itself rolls back.

**Why this priority**: Correctness safety net. Lower priority than the initial display because it only matters once mistakes happen, but it is essential for trust in the feature — a wrong server after undo would be worse than no indicator at all.

**Independent Test**: Advance a match several games deep (crossing at least one game boundary and, for doubles, at least one full 4-game rotation cycle), undo one or more points/games, and confirm the displayed server matches what it was before the undone action(s) were applied.

**Acceptance Scenarios**:

1. **Given** a game has just ended and the server has changed to reflect the new game, **When** the organizer undoes the game-ending point, **Then** the serve indicator reverts to the server of the game that was just undone.
2. **Given** a tie-break in progress where the server has already alternated once, **When** the organizer undoes a point, **Then** the serve indicator reverts to the correct prior server under the tie-break's 1-point/2-point alternation rule.
3. **Given** the organizer undoes points across a set boundary (undoing the last point of a completed set), **When** the undo completes, **Then** the serve indicator reflects the server from the reopened set at the exact score it was undone to.

---

### Edge Cases

- What server is shown before any points have been played in the match? (Game 1's server, per the singles/doubles starting rule — see FR-001, FR-002.)
- What happens to the serve indicator once the match is completed (no more games to play)? The indicator reflects the server of the last game played and does not imply another game is coming.
- How does the indicator behave immediately after a tie-break ends and the next set begins? It must resume the ordinary per-game alternation/rotation rule (not tie-break rules) starting from the correct next player.
- Doubles rotation must remain correct even if a set ends mid-cycle (e.g., the set-ending game is game 3 of the 4-player cycle) — game numbering for rotation purposes continues seamlessly into the next set rather than resetting the rotation to Team A's Player 1.
- Undo at the very first point of the match must correctly show "no server yet" or revert to the initial pre-match state without error.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST display, on the Live Scoring screen, the player currently serving, derived automatically from the match's current game/point counters — for singles matches, the server alternates between the two players every game, starting with Player A in game 1.
- **FR-002**: For doubles matches, the system MUST derive the current server from a fixed 4-player rotation order (Team A Player 1 → Team B Player 1 → Team A Player 2 → Team B Player 2 → repeat), advancing one position every game.
- **FR-003**: During a tie-break, the system MUST derive the current server using the tie-break-specific rule: the first point of the tie-break has a single server; every 2 points thereafter, the server alternates; the rotation continues from the same player order established during the set (does not restart from Player/Team A).
- **FR-004**: The system MUST NOT provide any control, field, or action allowing the organizer (or any other user) to manually set or override who is serving — the server is always 100% derived from existing score state.
- **FR-005**: When the organizer undoes a point or game, the system MUST recompute the current server from the resulting (rolled-back) score state, so the serve indicator is always consistent with the visible score after undo.
- **FR-006**: The system MUST display the same serve indicator, reflecting the same current server, on the Spectator view as on the organizer's Live Scoring screen, for the same match state.
- **FR-007**: The Spectator view's serve indicator MUST be read-only — no interaction on the spectator view can change whose serve is shown.
- **FR-008**: The serve indicator MUST update automatically whenever the organizer records a point, game, or set change, and whenever an undo occurs, without requiring a page reload by the organizer.
- **FR-009**: On the spectator view, the serve indicator MUST update within the same refresh cycle already used for score updates (no separate/slower refresh path for serve data).
- **FR-010**: The serve rotation (singles alternation or doubles 4-player cycle) MUST continue seamlessly across set boundaries within a match — the count of games used to derive the server is cumulative across the whole match, not reset at the start of each new set.
- **FR-011**: Doubles serve rotation MUST use a durable, stable designation of which player on each team is "Player 1" and which is "Player 2", fixed for the lifetime of the match (see Key Entities — Player Serve Order).

### Key Entities

- **Current Server**: A derived (not stored) value representing which individual player is serving right now. Computed from the match's existing game count, tie-break state, and point count; recalculated on every score change and every undo. Not persisted independently of the score state it's derived from.
- **Player Serve Order (doubles only)**: A stable designation of which of a team's two players is that team's "Player 1" vs. "Player 2" for serve-rotation purposes, fixed once the match starts. Required so the 4-player rotation (A1 → B1 → A2 → B2) is deterministic and reproducible from score state alone.

## Assumptions

- **Cross-set serve continuity**: Following standard tennis/padel convention, the serve alternation/rotation is continuous across the whole match — it is never reset back to Player/Team A at the start of a new set. Only the game count accumulated so far (across all sets) determines the current server.
- **Doubles "Player 1" / "Player 2" designation**: In the absence of an explicit organizer choice, each team's serve order follows the order the two players were entered when the match was created (first player entered = that team's Player 1). This mirrors how team rosters are already captured today; it is called out explicitly in FR-011 because the current retrieval path for a team's players does not yet guarantee this order is preserved reliably, which planning must account for.
- **Serve indicator after match completion**: Once a match is marked complete, the indicator simply reflects the server of the last game played rather than being hidden or erroring, since no further points can be recorded.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organizer can identify the current server on the Live Scoring screen at a glance, with no additional taps or navigation, at any point during the match.
- **SC-002**: Spectators see a server indicator that matches the organizer's view within the same latency as score updates already provide on the spectator view (no perceptible additional delay).
- **SC-003**: Across singles, doubles, and tie-break play, the displayed server is correct in 100% of game/point states reachable through normal scoring and through undo — verified by covering every position in the singles alternation, the doubles 4-cycle, and the tie-break 1-then-2 alternation, including undo back through each.
- **SC-004**: Zero paths exist in the product for a user to manually set or change who is serving; the server shown is always fully explained by the current score.
