# Feature Specification: Match Management

**Feature Branch**: `002-match-management`
**Created**: 2026-07-01
**Status**: Draft
**Input**: User description: "Build the match lifecycle and UI around the scoring-engine: creating matches, running the Live Scoring screen, and viewing ongoing/past matches. This feature owns persistence (Match, Team, Player, Score, score_events tables) and calls into the scoring-engine feature for all score calculations — it must never compute scoring logic itself."

## Clarifications

### Session 2026-07-02

- Q: Is a distinct read-only "Spectator View" in scope for v1? → A: No spectator view in v1 — organizer-only. Viewing requires being on the organizer's own device/session. Spectator/QR sharing fully deferred to v2.
- Q: What exactly does "Pause match" do — just disable buttons, or also surface visibly to others? → A: Pause disables scoring buttons AND shows a clear "Match Paused" banner/indicator on the Live Scoring screen for anyone who opens it, and the match is labeled distinctly as "Paused" in the Home screen's Ongoing list.
- Q: Is there authentication/match ownership in v1, or is it a single shared organizer role? → A: No authentication in v1 — all matches are globally visible/manageable by anyone with access to the app; single shared organizer role, no user accounts or match ownership field.
- Q: Does another tab/session need real-time live sync, or is manual reload sufficient? → A: Manual reload only — no live push sync. Each screen reflects state as of its last load or its own last action; another tab's changes appear only after a manual reload.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a new match (Priority: P1)

As a match organizer, I can create a new match by naming both teams, entering 2 players per team, and choosing match type (best-of-1 or best-of-3 sets) and whether tie-break is enabled, so the match is configured correctly before play starts.

**Why this priority**: Nothing else in this feature is reachable without a match existing first. This is the entry point for every other user story.

**Independent Test**: Submit the create-match form with valid data and verify a Match record is persisted with the exact configuration entered, status "ongoing", and an initialized zeroed Score state.

**Acceptance Scenarios**:

1. **Given** the Create Match screen, **When** the organizer enters team A name, team B name, 2 players per team, selects match type and tie-break setting, and submits, **Then** a Match record is persisted with those exact values, status "ongoing", and an associated Score record initialized to zero for points/games/sets on both teams.
2. **Given** a successfully created match, **When** the organizer is redirected, **Then** they land on the Live Scoring screen for that match showing the zeroed state.

---

### User Story 2 - Live Scoring screen and point recording (Priority: P1)

As a match organizer, I can view the Live Scoring screen for my match showing both teams' current points, games, and sets, and tap "Point Team A" / "Point Team B" to record a point, with the display updating immediately to reflect the scoring-engine's calculated state.

**Why this priority**: This is the core value of the product — live scorekeeping during a match. Without it there is no usable app.

**Independent Test**: Create a match, award points via the UI, and verify the displayed score matches the scoring-engine's state after each tap, including Deuce/Advantage/tie-break displays.

**Acceptance Scenarios**:

1. **Given** an ongoing match on the Live Scoring screen, **When** the organizer taps "Point Team A", **Then** the system sends the point-award action to the scoring-engine, persists the resulting state, and the screen updates within one interaction to show the new points/games/sets.
2. **Given** a match at 40-40, **When** a point is awarded, **Then** the screen displays "Deuce" or "Advantage" exactly as reported by the scoring-engine.
3. **Given** a match in tie-break mode, **When** a point is awarded, **Then** the screen displays numeric tie-break points (not Love/15/30/40).
4. **Given** an ongoing match, **When** the organizer taps a point button, **Then** the resulting score_event and updated Score record are persisted before the action is considered complete.

---

### User Story 3 - Undo last point (Priority: P1)

As a match organizer, I can tap "Undo last point" to revert the most recent scoring action, and the UI immediately reflects the reverted state.

**Why this priority**: Mis-taps during live, fast-paced play are inevitable; without undo, a single mistake permanently corrupts the match record.

**Independent Test**: Award several points, tap undo, and verify displayed state matches the state before the last point was awarded.

**Acceptance Scenarios**:

1. **Given** an ongoing match with at least one recorded point, **When** the organizer taps "Undo last point", **Then** the system asks the scoring-engine to revert the most recent event, persists the reverted state, and the screen updates to show the state exactly as it was before that point.
2. **Given** an ongoing match with no recorded points yet, **When** the organizer views the screen, **Then** the "Undo last point" control is disabled (or tapping it is a no-op that does not error).

---

### User Story 4 - Resume live state after reload (Priority: P1)

As a match organizer, if I refresh the page or the app is backgrounded and reopened mid-match, the Live Scoring screen loads the exact current state from persistence rather than resetting.

**Why this priority**: Matches run for extended periods on mobile devices where reloads, backgrounding, and connectivity drops are routine; losing state on reload would make the app unusable for real matches.

**Independent Test**: Award points, simulate a page reload against the persisted match, and verify the reloaded screen shows identical score state.

**Acceptance Scenarios**:

1. **Given** an ongoing match with recorded points, **When** the organizer reloads the page, **Then** the Live Scoring screen fetches current state from persistence and displays it identically to the state immediately before reload.
2. **Given** an ongoing match currently in tie-break mode, **When** the organizer reloads the page, **Then** the screen restores tie-break mode and numeric point display correctly, not the normal Love/15/30/40 display.

---

### User Story 5 - End match (Priority: P2)

As a match organizer, I can tap "End match" to finalize a match (only enabled once the scoring-engine reports the match as won), after which all scoring buttons are disabled and the match moves to history.

**Why this priority**: Finalizing a match is required to move it into history and stop further edits, but a match can still be scored correctly in real time without this control existing yet.

**Independent Test**: Complete a match to a winning condition, verify "End match" becomes available, tap it, and verify status becomes "completed" and point/undo buttons are disabled.

**Acceptance Scenarios**:

1. **Given** an ongoing match that has not yet reached a win condition, **When** the organizer views the Live Scoring screen, **Then** the "End match" control is disabled.
2. **Given** an ongoing match where the scoring-engine reports a win condition has been reached, **When** the organizer views the screen, **Then** the "End match" control becomes enabled.
3. **Given** a match eligible to end, **When** the organizer taps "End match", **Then** the Match status is persisted as "completed" and the point/undo/pause controls become disabled.

---

### User Story 6 - Home screen match lists (Priority: P2)

As a match organizer, from the Home screen I can see a list of ongoing matches and a list of past (completed) matches, and open either to view current or final scores.

**Why this priority**: Once more than one match exists, organizers need a way to find and resume or review them; this is not needed for a single match's lifecycle but is needed for real usage.

**Independent Test**: Create two matches, complete one, and verify the Home screen correctly lists one under "ongoing" and one under "past".

**Acceptance Scenarios**:

1. **Given** at least one match with status "ongoing" and one with status "completed", **When** the organizer opens the Home screen, **Then** the ongoing match appears only in the "Ongoing Matches" list and the completed match appears only in the "Past Matches" list.
2. **Given** the Home screen match lists, **When** the organizer selects any listed match, **Then** they are taken to the Live Scoring screen showing that match's current or final score.

---

### User Story 7 - Pause and resume match (Priority: P3)

As a match organizer, I can tap "Pause match" to temporarily halt scoring on a match without ending it, and resume later.

**Why this priority**: Useful for handling real-world interruptions (injuries, breaks) but the app is fully usable for scoring a match start-to-finish without it.

**Independent Test**: Pause an ongoing match, verify point buttons are disabled while paused, then resume and verify point buttons re-enable and prior state is unchanged.

**Acceptance Scenarios**:

1. **Given** an ongoing match, **When** the organizer taps "Pause match", **Then** the Match status is persisted as "paused", the point/undo controls become disabled, and a "Match Paused" banner is shown on the Live Scoring screen.
2. **Given** a paused match, **When** the organizer taps "Resume", **Then** the Match status returns to "ongoing", the point/undo controls re-enable, the paused banner is removed, and the score state is unchanged from the moment it was paused.
3. **Given** a paused match, **When** the organizer views the Home screen, **Then** the match appears in the Ongoing Matches list labeled distinctly as "Paused".

---

### Edge Cases

- Creating a match with missing required fields (team names, player names) must be rejected with a clear validation error, not silently defaulted.
- Attempting to award a point via a stale/cached UI state after the match has already ended elsewhere (e.g., two tabs open) must be rejected by the backend, not just hidden in the UI.
- Undo tapped when there is no prior action for that match must be disabled or a no-op, never error the page.
- Page reload occurring mid-tie-break must restore tie-break mode and numeric point display correctly, not fall back to normal scoring display.
- Network/request failure when awarding a point must not silently drop the action or double-count it on retry.
- Attempting to award a point or undo against a match whose status is "paused" or "completed" must be rejected by the backend.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST persist Match, Team, Player, and Score records as described in project-requirements.md section 10.
- **FR-002**: System MUST persist every scoring action as a score_event linked to its match, in order, for undo and history.
- **FR-003**: Users MUST be able to create a match with team names, 2 players per team, match type (best-of-1 or best-of-3 sets), and tie-break enabled/disabled.
- **FR-004**: System MUST reject match creation when required fields (team A name, team B name, or any of the 4 player names) are missing, returning a clear validation error without persisting a partial record.
- **FR-005**: System MUST delegate all point/game/set/match win calculations to the scoring-engine feature; this feature MUST NOT duplicate that logic.
- **FR-006**: System MUST reject scoring actions (point award, undo) against a match whose status is not "ongoing", including when the request originates from a stale client that has not yet learned the match ended or was paused.
- **FR-007**: System MUST restore full live state on page load/refresh from persisted data, not from client-side memory alone, including correctly restoring tie-break mode and numeric point display when applicable.
- **FR-008**: Users MUST be able to view separate lists of ongoing and past (completed) matches from the Home screen.
- **FR-009**: Users MUST be able to end a match only when the scoring-engine reports a win condition on that match's current state; ending a match transitions its status to "completed" and disables all scoring (point, undo, pause) controls.
- **FR-010**: The Live Scoring screen MUST be usable on mobile viewport widths and require no more than 2 taps to record a point.
- **FR-011**: System MUST allow an organizer to pause an ongoing match, which persists status "paused" and disables scoring actions, and to resume a paused match back to "ongoing" without altering the score state accumulated before the pause.
- **FR-012**: System MUST NOT silently drop or double-apply a point-award action when a network/request failure occurs; a retried request MUST be safe to resend without corrupting the score state.
- **FR-013**: This feature (v1) MUST be organizer-only — there is no distinct read-only spectator UI mode, and no QR-code or link-based sharing. Viewing a match's live or final score requires being on the organizer's own device/session. Spectator View and QR-code sharing are deferred entirely to v2.
- **FR-014**: When a match is paused, the Live Scoring screen MUST display a clear "Match Paused" banner/indicator (in addition to disabling scoring controls) so that anyone who opens that screen — including the organizer's other tabs/devices — immediately sees the paused state. The Home screen's Ongoing Matches list MUST label a paused match distinctly as "Paused" rather than showing it identically to a normally-ongoing match.
- **FR-015**: This feature (v1) MUST NOT require authentication or user accounts. There is a single, shared match organizer role; all matches are globally visible and manageable by anyone with access to the app, and no Match record has a per-user ownership field.
- **FR-016**: This feature (v1) MUST NOT provide real-time push synchronization between multiple open tabs/sessions viewing the same match. Each screen reflects state as of its last load or its own last successful action; state from actions taken elsewhere becomes visible only on the next manual reload, consistent with FR-006's rejection of stale actions and FR-007's reload-time state restoration.

### Key Entities

- **Match**: id, match_name, team_a_name, team_b_name, match_type (best-of-1 or best-of-3 sets), tie_break_enabled, status (ongoing/paused/completed), created_at.
- **Team**: id, match_id, team_name.
- **Player**: id, team_id, player_name (2 players per team).
- **Score**: match_id, live derived state mirrored from the scoring-engine (points/games/sets per team, tie-break flag) kept for fast reads without replaying the full event log.
- **ScoreEvent**: id, match_id, team, action_type, timestamp — append-only, ordered, the source of truth for undo and history; each event's resulting state is obtained from the scoring-engine.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A new match can be created and its first point recorded in under 30 seconds of UI interaction.
- **SC-002**: Refreshing the Live Scoring screen at any point during a match never loses or corrupts score state (100% of test scenarios pass).
- **SC-003**: All functional requirements above are covered by integration tests exercising the real persistence layer, not mocks.
- **SC-004**: Zero code path in this feature performs scoring arithmetic directly — verified by a code review checklist referencing the scoring-engine feature as the sole calculation source.
- **SC-005**: From the Home screen, organizers can correctly distinguish ongoing from past matches 100% of the time based on persisted status alone.

## Assumptions

- Match Name is optional (per project-requirements.md Create Match Screen fields); team names and all 4 player names are required.
- "Past matches" on the Home screen means matches with status "completed"; paused matches remain in the Ongoing Matches list (since they have not concluded) but are labeled distinctly as "Paused" per FR-014.
- Network retry safety (FR-012) assumes the client can safely resend a point-award request tied to the same logical action (e.g., idempotent by design or de-duplicated by the backend); exact mechanism is a planning-phase decision, not a scoping concern here.
