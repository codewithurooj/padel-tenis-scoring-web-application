# Feature Specification: Spectator Viewing, Singles Match Support & Final Score Breakdown

**Feature Branch**: `003-spectator-singles-scores`
**Created**: 2026-07-05
**Status**: Draft
**Input**: User description: "Spectator viewing, singles match support, and final score breakdown. This is a new feature building on top of the completed 002-match-management work (reuses the existing scoring engine, Match/Team/Player/Score data model, and API). Three capabilities: (1) Spectator live view — anyone with a shareable link/URL for a match can open a read-only view of the live score on their own device, with no scoring buttons, that updates automatically without a manual refresh, for ongoing/paused/completed matches. (2) Singles (1v1) match support — allow creating a match with 1 player per team instead of 2, alongside the existing doubles option; all match displays must correctly show 1 or 2 player names per team. (3) Final score breakdown on match end — show the full final score breakdown (all set scores, e.g. '6-4, 7-5'), not just which team won, on the Live Scoring page and wherever completed matches are displayed."

## Relationship to 002-match-management

This feature extends the completed `002-match-management` feature and explicitly revisits two of
its documented v1 decisions:

- 002's FR-013 deferred any spectator/read-only viewing to "v2" — this feature **is** that v2 capability.
- 002's FR-016 stated no real-time push sync between tabs/sessions. This feature introduces
  automatic live updates specifically for the new **spectator view**. The organizer's own Live
  Scoring page is unaffected by this feature and continues to update only on its own actions or a
  manual reload, unless a future feature says otherwise.
- 002's FR-015 (no authentication, no user accounts, single shared organizer role) remains
  unchanged and is the basis for the spectator view also requiring no sign-in (see Assumptions).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Spectator live view (Priority: P1)

As anyone who has been given a match's link (a friend, family member, or other spectator not
running the scoring controls), I can open that link on my own device and see the current score
update live as the organizer records points, pauses, resumes, or ends the match — without any
scoring controls and without needing to manually reload the page.

**Why this priority**: This is the headline new capability of the feature — it lets people who
aren't the organizer follow a match in real time, which is the whole point of the request. It is
independently valuable and testable without the other two capabilities existing.

**Independent Test**: From an organizer's device, create a match and start scoring it. From a
second, unrelated device/browser session, open the match's spectator link and confirm: no
point/undo/pause/end controls are present, the displayed score matches the organizer's screen, and
new points/pauses/resumes/match-end recorded by the organizer appear on the spectator's screen
without the spectator reloading.

**Acceptance Scenarios**:

1. **Given** an ongoing match, **When** a spectator opens that match's shareable link, **Then**
   they see the current points/games/sets exactly as the organizer's screen shows them, and no
   "Point Team A/B", "Undo", "Pause"/"Resume", or "End match" controls are present anywhere on the
   page.
2. **Given** a spectator viewing an ongoing match, **When** the organizer records a point on their
   own device, **Then** the spectator's screen updates to reflect the new score without the
   spectator refreshing or navigating.
3. **Given** a spectator viewing a match, **When** the organizer pauses the match, **Then** the
   spectator's screen shows a clear paused indication (consistent with the organizer's own paused
   banner) without the spectator reloading.
4. **Given** a spectator viewing a paused match, **When** the organizer resumes it, **Then** the
   spectator's screen reflects the resumed state without reloading.
5. **Given** a spectator viewing an ongoing or paused match, **When** the organizer ends the match,
   **Then** the spectator's screen updates to show the match as completed, including the final
   score breakdown (User Story 3), without reloading.
6. **Given** a match that has already reached "completed" status before the spectator ever opens
   the link, **When** the spectator opens the link, **Then** they immediately see the final result,
   not an ongoing-looking screen.
7. **Given** a link containing a match identifier that does not exist, **When** anyone opens it,
   **Then** they see a clear "match not found" message rather than an error page or a blank
   scoring-like screen.

---

### User Story 2 - Singles (1v1) match support (Priority: P2)

As a match organizer, when creating a new match I can choose "Singles" (1 player per team) as an
alternative to the existing "Doubles" (2 players per team) option, and every place the match's
teams are shown afterward correctly reflects however many players I entered.

**Why this priority**: Expands who can use the app (1v1 play is common in both tennis and padel)
without touching scoring logic at all. It's independent of the spectator view and the final-score
breakdown — either could ship without it.

**Independent Test**: Create a match choosing "Singles" and entering 1 player name per team; verify
the match is created successfully with exactly 1 player per team, and that the Live Scoring page,
spectator view, Home screen match lists, and match detail view all display exactly that 1 player
name per team (not a blank second player slot).

**Acceptance Scenarios**:

1. **Given** the Create Match screen, **When** the organizer selects "Singles" and enters exactly 1
   player name per team (plus team names, match type, and tie-break setting as today), **Then** the
   match is created successfully with exactly 1 player recorded per team.
2. **Given** the Create Match screen, **When** the organizer selects "Singles" but leaves a
   player-name field blank, **Then** the same required-field validation behavior as today's
   doubles flow applies (clear error, nothing persisted).
3. **Given** the Create Match screen, **When** the organizer selects "Doubles" (the existing
   default), **Then** the form behaves exactly as it does today, requiring 2 player names per team.
4. **Given** a singles match, **When** the organizer or a spectator views the Live Scoring page or
   the spectator view (the two places player names are shown today — the Home screen's match
   lists show team names only, not player names, for singles and doubles alike, unchanged from
   002), **Then** each team is shown with its single player's name and no placeholder or blank
   slot for a second player.
5. **Given** a singles match in progress, **When** points are awarded, undone, paused, resumed, or
   the match is ended, **Then** all scoring behavior (points, games, sets, deuce/advantage,
   tie-break, win detection) proceeds identically to a doubles match — team size has no effect on
   scoring rules.

---

### User Story 3 - Final score breakdown on match end (Priority: P3)

As a match organizer (or spectator), once a match is completed, I can see the full set-by-set score
breakdown (e.g., "6-4, 7-5"), not just an indication of which team won.

**Why this priority**: A meaningful improvement to how a finished match is presented, but it's a
display-only enhancement to matches that already end correctly today — the app is fully usable
without it.

**Independent Test**: Play a match to completion across multiple sets (including at least one set
decided by a tie-break), end it, and verify the full set-by-set breakdown is shown correctly on the
Live Scoring page immediately after ending, and wherever else the completed match is displayed.

**Acceptance Scenarios**:

1. **Given** a match that has just been ended, **When** the organizer views the Live Scoring page,
   **Then** it shows the game score of every set played, in order (e.g., "6-4, 7-5"), in addition to
   indicating which team won.
2. **Given** a completed match, **When** it is opened again later by tapping into it from the Home
   screen's Past Matches list, or via its spectator view, **Then** the same full set-by-set
   breakdown is shown, not only the winner. (The Past Matches list row itself continues to show
   only team names and status, unchanged from 002 — the breakdown appears on the match's own page,
   not inline in the list.)
3. **Given** a completed match where the deciding set was won via tie-break, **When** the breakdown
   is displayed, **Then** that set's entry clearly indicates the tie-break result (e.g., "7-6(5)"),
   distinguishing it from a set won outright.
4. **Given** a completed match with no tie-break sets at all, **When** the breakdown is displayed,
   **Then** every set is shown as a plain game score with no tie-break notation.

---

### Edge Cases

- Opening a spectator link for a match ID that doesn't exist must show a clear not-found message,
  never a broken or scoring-capable page.
- A spectator's view must never expose any control that could mutate the match (point, undo,
  pause, resume, end) under any match status, including via browser dev tools reissuing the same
  page — the read-only guarantee is enforced by what the view fetches/renders, not just by hiding
  buttons.
- Multiple spectators viewing the same match simultaneously must all independently converge to the
  same score as the organizer records it, with no spectator able to affect another's view.
- A singles match must never display a blank/placeholder second player slot anywhere a doubles
  match would show two names.
- Existing matches created before this feature shipped (all doubles, by construction of
  002-match-management) must continue to work unchanged: spectator view, singles/doubles display,
  and final score breakdown must all function correctly against that pre-existing data without any
  manual data migration.
- A match that ends in the minimum possible sets (e.g., straight sets in a best-of-3) must show a
  breakdown with exactly that many set entries — no placeholder entries for sets never played.
- If the organizer records a point immediately after a spectator's page loads but before the
  spectator has visibly rendered the current state, the spectator must still end up showing the
  latest state (no lost update).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST provide a distinct, read-only spectator view for every match, reachable
  via its own shareable link, separate from the organizer's Live Scoring page.
- **FR-002**: The spectator view MUST NOT render or expose any scoring control (point award, undo,
  pause, resume, end match) under any match status.
- **FR-003**: The spectator view MUST require no sign-in, account, or organizer-specific
  permission to open — consistent with 002-match-management's no-authentication model (FR-015).
- **FR-004**: The spectator view MUST automatically reflect new points, pauses, resumes, and match
  completion recorded by the organizer, without the spectator manually reloading the page.
- **FR-005**: The spectator view MUST correctly display matches in ONGOING, PAUSED, and COMPLETED
  status: live score for ONGOING, live score plus a clear paused indication for PAUSED, and the
  final result (including the full score breakdown, FR-012) for COMPLETED.
- **FR-006**: The Live Scoring page MUST give the organizer an easy way to obtain the current
  match's spectator link (e.g., a copy-link action).
- **FR-007**: Opening a spectator link for a match identifier that does not exist MUST show a clear
  "match not found" message rather than an error page.
- **FR-008**: The Create Match form MUST let the organizer choose between "Singles" (1 player per
  team) and "Doubles" (2 players per team, the existing behavior).
- **FR-009**: System MUST require exactly 1 player name per team when Singles is selected, and
  exactly 2 player names per team when Doubles is selected, applying the same required-field
  validation behavior as today's doubles-only flow (002-match-management FR-004) in either case.
- **FR-010**: Every match display that shows player names (the Live Scoring page and the
  spectator view — the only two surfaces that render player names today; the Home screen's match
  lists show team names only, for singles and doubles alike, unchanged from
  002-match-management) MUST show exactly the players recorded for that match — 1 name per team
  for singles, 2 for doubles — with no blank or placeholder slots.
- **FR-011**: Team size (singles vs. doubles) MUST have no effect on scoring rules — point, game,
  set, deuce/advantage, tie-break, and win-condition behavior MUST remain identical regardless of
  team size, per 002-match-management FR-005 (scoring logic lives only in the scoring-engine).
- **FR-012**: Once a match reaches COMPLETED status, the system MUST display the full final score
  breakdown — the game score of every set played, in order (e.g., "6-4, 7-5") — not only which team
  won.
- **FR-013**: The final score breakdown MUST appear on the Live Scoring page immediately once the
  match is ended, and on the spectator view for that match. (The Home screen's Past Matches list
  row itself continues to show only team names and status, unchanged from 002 — the breakdown is
  reached by opening the match, not shown inline in the list.)
- **FR-014**: The final score breakdown MUST distinguish a set decided by a tie-break from one won
  outright (e.g., "7-6(5)" vs. "6-4"), using each set's actual recorded games and, when applicable,
  tie-break points.

### Key Entities

- **Match, Team, Player, Score, ScoreEvent**: reused unchanged from 002-match-management, except:
  - **Team → Player**: the relationship must support either 1 or 2 Player rows per Team (currently
    always exactly 2), to represent singles vs. doubles.
- No new persisted entities are introduced. The spectator view reads the same Match/Team/Player/
  Score state the organizer's Live Scoring page already reads; the final score breakdown is derived
  from the existing ordered ScoreEvent log (each event's recorded resulting state) rather than a new
  stored field.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A spectator opening a match's link can identify the current score within 5 seconds of
  the page loading, with zero scoring controls visible, on 100% of tested ongoing/paused/completed
  matches.
- **SC-002**: A point recorded by the organizer becomes visible on an already-open spectator view
  within 5 seconds, without any manual action by the spectator, in 100% of tested cases.
- **SC-003**: Organizers can create a singles match through the same Create Match flow used for
  doubles today, with exactly one additional selection (team size) and no other added steps.
- **SC-004**: 100% of match displays that show player names (Live Scoring page, spectator view)
  show the correct number of player names (1 or 2) for every match, with zero instances of a blank
  or placeholder player slot.
- **SC-005**: 100% of completed matches, on both the Live Scoring page and the spectator view, show
  the full set-by-set score breakdown rather than only a winner indication, with tie-break sets
  correctly distinguished from sets won outright.

## Assumptions

- **No authentication for spectators**: consistent with 002-match-management's no-accounts,
  no-ownership model, the spectator view requires no sign-in; the match identifier embedded in the
  link is the only access control, matching how the organizer's own match pages already work today.
- **Every match automatically has a spectator link**: there is no separate "enable sharing" toggle
  the organizer must activate — the read-only view is reachable for any match, by construction,
  the moment it's created. FR-006 (an easy way to obtain the link) is about discoverability, not
  gating access.
- **Live-update mechanism is an implementation choice**: this spec requires the spectator view to
  update automatically within a few seconds (SC-002) but does not prescribe polling vs. push —
  that's a planning-phase decision.
- **Tie-break notation**: a set decided by a tie-break is shown as the game score with the
  tie-break's losing side's points in parentheses (e.g., "7-6(5)"), matching standard tennis/padel
  scoreboard convention. This is a display convention, not a new scoring rule.
- **Symmetric team size**: a match is either singles (1 player on both teams) or doubles (2 players
  on both teams) — this feature does not introduce mixed team sizes within a single match.
- **Organizer-side live sync unchanged**: 002-match-management's FR-016 (no real-time push sync
  between organizer tabs/sessions) still applies to the organizer's own Live Scoring page; only the
  new spectator view gets automatic live updates.
