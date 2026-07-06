# Quickstart: Spectator Viewing, Singles Match Support & Final Score Breakdown

**Feature**: 003-spectator-singles-scores | **Date**: 2026-07-05

This walks through validating the feature end-to-end once implemented — it doubles as the
manual smoke test and the backbone for the Playwright e2e test from research.md #1/#2.
Assumes the local stack from 002-match-management's quickstart.md is already running
(migrations applied, backend on :8001, frontend on :3000) — this feature adds no migration.

## 1. Singles match creation and display

1. Open the Home screen, click "Create New Match".
2. Select "Singles" (1 player per team) instead of the default "Doubles".
   - **Expect**: the form now shows exactly 1 player-name field per team, not 2.
3. Enter team names, 1 player name per team, choose match type and tie-break setting, submit.
   - **Expect**: redirected to `/matches/{id}`, showing each team's single player name (no
     blank second slot).
4. Leave a player-name field blank and submit.
   - **Expect**: same clear validation error behavior as doubles today; nothing persisted.
5. Check the Home screen's Ongoing Matches list.
   - **Expect**: unchanged from 002 — shows team names and status only, no player names,
     regardless of singles/doubles.
6. Open the match's spectator link (see section 2 below).
   - **Expect**: shows exactly 1 player name per team for this match, no blank second slot.
7. Create a second match choosing "Doubles" (2 players per team).
   - **Expect**: unchanged from 002 — 2 player-name fields, both required, both displayed on
     the Live Scoring page and spectator view.

## 2. Spectator live view

1. On the singles match from step 1, open the Live Scoring page and use the new "Copy
   spectator link" action.
   - **Expect**: a link is copied (or shown) pointing at a different path than the current
     page (e.g. `/matches/{id}/watch`).
2. Open that link in a second browser (or a private/incognito window, to simulate a different
   device with no shared state).
   - **Expect**: the current score is shown, matching the organizer's screen; no "Point Team
     A/B", "Undo", "Pause"/"Resume", or "End match" controls appear anywhere on the page.
3. From the organizer's window, tap "Point Team A".
   - **Expect**: within a few seconds, the spectator window's score updates to match, without
     the spectator reloading or clicking anything.
4. From the organizer's window, tap "Pause match".
   - **Expect**: the spectator window shows a paused indication within a few seconds, with no
     reload.
5. Resume the match from the organizer's window.
   - **Expect**: the spectator window reflects the resumed state within a few seconds.
6. Drive the match to completion and tap "End match" from the organizer's window.
   - **Expect**: the spectator window updates to show the match as completed, including the
     final score breakdown (section 3 below), within a few seconds, with no reload.
7. Open the same spectator link fresh (new tab) now that the match is completed.
   - **Expect**: the final result is shown immediately — no "ongoing"-looking transient state.
8. Open a spectator link for a made-up/nonexistent match id.
   - **Expect**: a clear "match not found" message, not an error page or a scoring-like UI.

## 3. Final score breakdown on match end

1. Play a match to completion across multiple sets, including driving at least one set to a
   6-6 tie-break and winning it.
2. Immediately after tapping "End match" on the organizer's Live Scoring page.
   - **Expect**: the page shows the full set-by-set score (e.g., "6-4, 7-6(5)"), not just an
     indication of which team won. The tie-break set is visibly distinguished (e.g., the
     "(5)" notation) from a set won outright.
3. Navigate away and reopen the match from the Home screen's Past Matches list.
   - **Expect**: the same full breakdown is shown again.
4. Open the same match's spectator link.
   - **Expect**: the spectator view shows the identical breakdown.
5. Repeat with a match that ends in straight sets with no tie-break at all.
   - **Expect**: every set entry is a plain game score (e.g., "6-4, 6-3") with no tie-break
     notation on any set.

## 4. Automated verification

```bash
# Backend: unit (including new set_history.py tests) + contract + integration
cd backend
pytest

# Frontend: component/unit tests
cd frontend
npm run test

# End-to-end, including the new spectator-view flow (two browser contexts)
cd frontend
npm run test:e2e
```

All of the above must pass, consistent with 002's SC-003 (integration tests exercise real
persistence, not mocks) and Constitution Principle VI.
