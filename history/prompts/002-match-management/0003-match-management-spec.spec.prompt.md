---
id: 0003
title: Match management spec
stage: spec
date: 2026-07-01
surface: agent
model: claude-sonnet-5
feature: 002-match-management
branch: 002-match-management
user: fatimaurooj152@gmail.com
command: /sp.specify
labels: ["spec", "match-management", "persistence", "live-scoring"]
links:
  spec: specs/002-match-management/spec.md
  ticket: null
  adr: null
  pr: null
files:
 - specs/002-match-management/spec.md
 - specs/002-match-management/checklists/requirements.md
tests:
 - none (spec-only change; tests to be authored during /sp.plan and /sp.tasks per TDD principle)
---

## Prompt

/sp.specify

  Feature: match-management

  Build the match lifecycle and UI around the scoring-engine: creating matches,
  running the Live Scoring screen, and viewing ongoing/past matches. This
  feature owns persistence (Match, Team, Player, Score, score_events tables)
  and calls into the scoring-engine feature for all score calculations — it
  must never compute scoring logic itself.

  User Stories (priority order):

  1. (P1) As a match organizer, I can create a new match by naming both teams,
     entering 2 players per team, and choosing match type (best-of-1 or
     best-of-3 sets) and whether tie-break is enabled, so the match is
     configured correctly before play starts.
     Independent test: submit the create-match form with valid data and
     verify a Match record is persisted with the exact configuration entered,
     status "ongoing", and an initialized zeroed Score state.

  2. (P1) As a match organizer, I can view the Live Scoring screen for my
     match showing both teams' current points, games, and sets, and tap
     "Point Team A" / "Point Team B" to record a point, with the display
     updating immediately to reflect the scoring-engine's calculated state.
     Independent test: create a match, award points via the UI, and verify
     the displayed score matches the scoring-engine's state after each tap,
     including Deuce/Advantage/tie-break displays.

  3. (P1) As a match organizer, I can tap "Undo last point" to revert the most
     recent scoring action, and the UI immediately reflects the reverted
     state.
     Independent test: award several points, tap undo, and verify displayed
     state matches the state before the last point was awarded.

  4. (P1) As a match organizer, if I refresh the page or the app is
     backgrounded and reopened mid-match, the Live Scoring screen loads the
     exact current state from persistence rather than resetting.
     Independent test: award points, simulate a page reload against the
     persisted match, and verify the reloaded screen shows identical score
     state.

  5. (P2) As a match organizer, I can tap "End match" to finalize a match
     (only enabled once the scoring-engine reports the match as won), after
     which all scoring buttons are disabled and the match moves to history.
     Independent test: complete a match to a winning condition, verify "End
     match" becomes available, tap it, and verify status becomes "completed"
     and point/undo buttons are disabled.

  6. (P2) As a match organizer, from the Home screen I can see a list of
     ongoing matches and a list of past (completed) matches, and open either
     to view current or final scores.
     Independent test: create two matches, complete one, and verify the Home
     screen correctly lists one under "ongoing" and one under "past".

  7. (P3) As a match organizer, I can tap "Pause match" to temporarily halt
     scoring on a match without ending it, and resume later.
     Independent test: pause an ongoing match, verify point buttons are
     disabled while paused, then resume and verify point buttons re-enable
     and prior state is unchanged.

  Edge Cases (must be covered by tests):
  - Creating a match with missing required fields (team names, player names)
    must be rejected with a clear validation error, not silently defaulted.
  - Attempting to award a point via a stale/cached UI state after the match
    has already ended elsewhere (e.g., two tabs open) must be rejected by the
    backend, not just hidden in the UI.
  - Undo tapped when there is no prior action for that match (button should
    be disabled or a no-op, never error the page).
  - Page reload occurring mid-tie-break must restore tie-break mode and
    numeric point display correctly, not fall back to normal scoring display.
  - Network/request failure when awarding a point must not silently drop the
    action or double-count it on retry.

  Functional Requirements:
  - System MUST persist Match, Team, Player, and Score records as described
    in project-requirements.md section 10.
  - System MUST persist every scoring action as a score_event linked to its
    match, in order, for undo and history.
  - Users MUST be able to create a match with team names, 2 players per team,
    match type, and tie-break enabled/disabled.
  - System MUST delegate all point/game/set/match win calculations to the
    scoring-engine feature; this feature MUST NOT duplicate that logic.
  - System MUST reject scoring actions against a match whose status is not
    "ongoing".
  - System MUST restore full live state on page load/refresh from persisted
    data, not from client-side memory alone.
  - Users MUST be able to view separate lists of ongoing and past matches
    from the Home screen.
  - Users MUST be able to end a match only when the scoring-engine reports a
    win condition, transitioning status to "completed".
  - The Live Scoring screen MUST be usable on mobile viewport widths and
    require no more than 2 taps to record a point.

  Key Entities:
  - Match: id, match_name, team_a_name, team_b_name, match_type,
    tie_break_enabled, status (ongoing/paused/completed), created_at.
  - Team: id, match_id, team_name.
  - Player: id, team_id, player_name.
  - Score: match_id, live derived state mirrored from the scoring-engine
    (points/games/sets per team, tie-break flag) for fast reads.
  - ScoreEvent: id, match_id, team, action_type, timestamp — append-only,
    source of truth for undo and history.

  NEEDS CLARIFICATION:
  - Is a distinct read-only "Spectator View" in scope for v1 (a second UI mode
    with no scoring buttons, viewable by others), or is v1 organizer-only with
    spectator/QR-sharing deferred entirely to v2? project-requirements.md
    lists "Spectator View" under user roles but QR sharing under v2 features —
    flag this ambiguity for /sp.clarify.
  - What exactly does "Pause match" do — does it just disable scoring buttons,
    or does it need to be visibly surfaced to anyone else viewing the match?
    Flag for /sp.clarify.

  Success Criteria:
  - SC-001: A new match can be created and its first point recorded in under
    30 seconds of UI interaction.
  - SC-002: Refreshing the Live Scoring screen at any point during a match
    never loses or corrupts score state (100% of test scenarios pass).
  - SC-003: All functional requirements above are covered by integration
    tests exercising the real persistence layer, not mocks.
  - SC-004: Zero code path in this feature performs scoring arithmetic
    directly — verified by code review checklist referencing the
    scoring-engine feature as the sole calculation source.

## Response snapshot

Fetched remote/local branches and existing specs directories for the `match-management`
short-name — none found, so this is feature 002. The PowerShell `create-new-feature.ps1`
script partially failed on `-Json`/positional-argument parsing (same class of issue seen on
001-scoring-engine), but did create and check out branch `002-match-management` and an empty
`specs/002-match-management/spec.md` template. Completed the rest with agent-native file tools.

Translated the 7 prioritized user stories (4×P1, 2×P2, 1×P3) into User Scenarios with
Given/When/Then acceptance scenarios, carried forward all 6 edge cases (plus one added: rejecting
scoring actions against paused matches), and expanded functional requirements into FR-001..FR-014,
covering persistence of Match/Team/Player/Score, append-only ScoreEvent logging, delegation of all
scoring math to the scoring-engine feature (never duplicated here), rejection of actions on
non-"ongoing" matches including stale-client cases, full state restoration on reload (including
tie-break display), Home screen ongoing/past lists, win-gated "End match", mobile 2-tap constraint,
pause/resume, and network-retry safety. Documented Match/Team/Player/Score/ScoreEvent as Key
Entities and carried forward SC-001..SC-004 plus an added SC-005 for Home screen list correctness.

Both NEEDS CLARIFICATION items from the user's input (Spectator View v1 scope; exact semantics of
"Pause match") were deliberately left as `[NEEDS CLARIFICATION]` markers in FR-013/FR-014 rather
than resolved with assumed defaults — the user explicitly asked twice to "flag this ambiguity for
/sp.clarify", so resolving them silently here would have overridden that instruction. Everything
else with a reasonable default (Match Name optional, paused matches still counted as "ongoing" for
list placement, retry-safety mechanism deferred to planning) was captured in the Assumptions
section instead.

Generated `specs/002-match-management/checklists/requirements.md`; all items pass except "No
[NEEDS CLARIFICATION] markers remain" (intentionally incomplete, with a note pointing to
`/sp.clarify`).

## Outcome

- ✅ Impact: Feature spec for match creation, live scoring UI, undo, reload-safe persistence, match lifecycle (pause/end), and the Home screen's ongoing/past lists is complete and scoped to delegate all scoring math to 001-scoring-engine.
- 🧪 Tests: none yet — TDD tests to be authored starting in `/sp.plan` / `/sp.tasks` per constitution Principle I.
- 📁 Files: specs/002-match-management/spec.md; specs/002-match-management/checklists/requirements.md
- 🔁 Next prompts: /sp.clarify to resolve FR-013 (Spectator View v1 scope) and FR-014 (Pause match semantics) before /sp.plan.
- 🧠 Reflection: create-new-feature.ps1 continues to fail on argument parsing in this environment (same symptom as 001-scoring-engine); agent-native fallback closed the gap. Worth fixing the script directly rather than repeating the fallback on every future feature.

## Evaluation notes (flywheel)

- Failure modes observed: create-new-feature.ps1 threw "A positional parameter cannot be found that accepts argument 'prompts'" — likely an unescaped/positional-argument issue with the long multi-line feature description string; branch checkout still succeeded before the failure.
- Graders run and results (PASS/FAIL): Spec Quality Checklist — PASS except "No NEEDS CLARIFICATION markers remain" (expected/intentional FAIL, 2 markers, both flagged by user for /sp.clarify).
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): Inspect create-new-feature.ps1's parameter binding for the description argument when combined with -Json/-Number/-ShortName and a long multi-line string; consider quoting/positional-order fix so this stops recurring per feature.
