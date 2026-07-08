# Quickstart: Verifying the Serve Indicator

Manual verification steps once implementation is complete. Assumes the backend (`uvicorn`) and frontend (`next dev`) are both running locally per the existing repo setup.

## 1. Singles rotation

1. Create a new singles match (1 player per team), Best of 3, tie-break enabled.
2. Open the Live Scoring screen. **Expect**: Team A's player shown as serving (game 1).
3. Score points until game 1 is won by either team. **Expect**: server flips to Team B's player.
4. Continue scoring through game 2, 3, 4… **Expect**: server alternates every game, regardless of who wins each game.
5. Open the Spectator view (via "Copy spectator link") in a second tab. **Expect**: same server shown, updating within ~3s of each point (existing poll interval).

## 2. Doubles rotation

1. Create a new doubles match (2 players per team).
2. Game 1: **Expect** Team A's *first* submitted player serving.
3. Win game 1 → Game 2: **Expect** Team B's *first* submitted player serving.
4. Win game 2 → Game 3: **Expect** Team A's *second* submitted player serving.
5. Win game 3 → Game 4: **Expect** Team B's *second* submitted player serving.
6. Win game 4 → Game 5: **Expect** rotation repeats — Team A's first player again.
7. Continue into set 2 (after set 1 ends): **Expect** the rotation continues counting games cumulatively — it does NOT reset to Team A's first player at the start of set 2 unless that's genuinely next in the cumulative sequence.

## 3. Tie-break

1. Drive a set to 6-6 with tie-break enabled.
2. **Expect**: at the first point of the tie-break, the server shown is whoever was next in the established rotation (not reset to Team/Player A).
3. Score 1 point. **Expect**: server changes after exactly this first point.
4. Score 2 more points. **Expect**: server changes again after these 2 points (not after 1).
5. Repeat — **Expect**: server changes every 2 points from here on.

## 4. No manual override

1. On the Live Scoring screen, confirm there is no button, tap target, or menu item anywhere that lets the organizer pick or change who is serving.
2. Confirm the same on the Spectator view.

## 5. Undo correctness

1. Advance a doubles match to game 3 (Team A's second player serving).
2. Undo the last point of game 2 (the point that ended game 2). **Expect**: server reverts to show Team B's first player (game 2's server), not Team A's second player.
3. Undo across a set boundary: win a set, then undo the set-winning point. **Expect**: server reverts to the correct mid-set server for the reopened set.

## 6. Match completion

1. Finish a match (win the required number of sets).
2. **Expect**: the serve indicator still shows the server of the last game played (per spec Assumptions) — it does not error, disappear unexpectedly, or show a stale/incorrect player.
