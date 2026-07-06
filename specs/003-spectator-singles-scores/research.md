# Research: Spectator Viewing, Singles Match Support & Final Score Breakdown

**Feature**: 003-spectator-singles-scores | **Date**: 2026-07-05

No `[NEEDS CLARIFICATION]` markers were left in spec.md's Technical Context — this feature's
unknowns were all resolvable from the existing 002-match-management codebase and the
constitution. Each decision below replaces one candidate ambiguity.

## #1: Real-time update mechanism for the spectator view

**Decision**: Client-side polling. The spectator page fetches `GET /matches/{matchId}`
(the existing, unmodified endpoint) on a fixed interval (~3s) via `setInterval` in the
frontend, using the existing `api-client.ts`. No WebSockets, no Server-Sent Events, no new
backend endpoint.

**Rationale**: Constitution Principle IV explicitly names both "WebSockets via FastAPI, or
polling" as approved options for "real-time/refresh-safe state" — either is compliant.
Given the app's casual/friendly-match scale (a handful of spectators per match, not
high-concurrency broadcast), polling delivers spec SC-002's ~5s freshness target with zero
new infrastructure: no connection lifecycle to manage, no reconnect/backoff logic, no change
to how the backend is hosted (Render) or how the frontend is hosted (Vercel, where
long-lived WebSocket connections from serverless/edge functions are awkward). It also means
the spectator view and the organizer's existing `GET /matches/{matchId}` call share the exact
same request shape and code path — the only new frontend logic is "call it again in 3s."
This is the simplest option that meets the stated success criteria (Principle III).

**Alternatives considered**:
- **WebSockets via FastAPI**: rejected for this feature's scale. Requires connection
  management (auth-free but still needs lifecycle handling on reconnect/drop), a persistent
  connection per spectator, and more deployment care on Render; buys lower latency than
  polling provides no user-visible benefit against a ~5s target for a casual scoring app.
- **Server-Sent Events (SSE)**: rejected — marginally simpler than WebSockets but still an
  unusual one-way-push pattern requiring careful timeout/proxy handling on Vercel/Render that
  adds real implementation and testing cost for no benefit over polling at this scale.

**Follow-up**: This is an architecturally significant decision per the constitution's
Governance section ("how real-time sync works... requires an ADR before implementation
begins"), independent of Principle IV already permitting polling as an option. An ADR
suggestion will be surfaced after this plan is reported; not auto-created.

## #2: Enforcing the spectator view's read-only guarantee

**Decision**: A distinct Next.js route (`frontend/src/app/matches/[matchId]/watch/page.tsx`)
that only ever calls `getMatch()` (GET) from `api-client.ts` — it never imports or renders
`ScoringControls`, and it holds no handlers for point/undo/pause/resume/end actions at all.
The organizer's existing `frontend/src/app/matches/[matchId]/page.tsx` is untouched except for
adding a "Copy spectator link" action.

**Rationale**: Spec's Edge Cases explicitly require the read-only guarantee to be "enforced
by what the view fetches/renders, not just by hiding buttons." Giving the spectator route its
own component tree that structurally has no access to any mutating API-client function (no
`awardPoint`/`undo`/`pauseMatch`/`resumeMatch`/`endMatch` import at all) makes an accidental
mutating control impossible to introduce by CSS/prop mistake, not just unlikely. No backend
change is needed: `GET /matches/{matchId}` was already unauthenticated and read-only in 002.

**Alternatives considered**:
- **One shared page with a `readOnly` prop gating the controls**: rejected — a boolean prop
  toggling whether `ScoringControls` renders still means the mutating handlers
  (`handlePoint`, `handleUndo`, etc.) and their `api-client` imports exist in the same module
  the spectator's bundle loads, one prop-default bug away from a real exposure. A separate
  route with no such imports at all is strictly safer and is barely more code (Principle III
  — this is not over-engineering, it's the smaller-blast-radius option).

## #3: Data model for singles vs. doubles

**Decision**: No new `Match` column, no Alembic migration. Relax
`CreateMatchRequest.team_a_players`/`team_b_players` from `minItems: 2, maxItems: 2` to
`minItems: 1, maxItems: 2`, and add one cross-field validation rule in
`match_service.create_match`: both arrays must have the *same* length (1 or 2). The `Player`
table already has no DB-level cardinality constraint (`backend/src/models/player.py` docstring:
"enforced at the service layer... rather than a DB-level CHECK"), so relaxing that
service-layer rule from "exactly 2" to "1 or 2, matching" requires touching only
`match_service.py` and `api/schemas.py`. Team size (singles vs. doubles) is inferred
everywhere by `len(team_a_players)` / `len(players_a)` — there is no separate flag that could
drift from the actual `Player` rows.

**Rationale**: Single source of truth (the actual persisted `Player` rows) beats a
denormalized `team_size` enum that must be kept in sync for a value nothing else needs to
filter or query on. Zero migration is a direct, deliberate simplicity win (Principle III) —
existing matches (always exactly 2 players per team, by construction of 002) need no backfill
because "2" already satisfies the relaxed "1 or 2" rule unchanged.

**Alternatives considered**:
- **`Match.team_size: enum(SINGLES, DOUBLES)` column**: rejected — redundant with the actual
  `Player` row count, requires an Alembic migration + a `server_default` backfill for
  existing rows, and introduces a second thing (column vs. actual rows) that a future bug
  could let drift out of sync. No current requirement needs to query "all singles matches" or
  similar, so the column would carry cost with no read benefit.

## #4: Deriving the final per-set score breakdown

**Decision**: Add one new pure function, `derive_set_scores`, in a new module
`backend/src/scoring_engine/set_history.py` (the engine's existing `engine.py`/`models.py`
files are not modified — this is additive). It takes the ordered list of `ScoreEvent`s already
loaded by `_load_engine_for_match` and returns `list[SetScore]`, one entry per *completed* set,
by walking events in order and detecting where `resulting_state.sets_a` or `.sets_b` increases
relative to the previous state:

- The just-finished set's game score is `(prev.games_a + 1, prev.games_b)` or
  `(prev.games_a, prev.games_b + 1)` depending on which side's point triggered the increment
  (`engine.py`'s `_award_normal_point`/`_award_tie_break_point` reset `games_a`/`games_b` to
  `0, 0` in the *same* state transition that increments `sets_a`/`sets_b`, so the peak game
  score is never itself persisted as its own snapshot — it must be reconstructed from the
  *previous* event's games plus the triggering team's +1).
- If the *previous* event's `resulting_is_tie_break` was `True` (i.e., this set was decided by
  a tie-break), the winning side's displayed game count is fixed at `7` (not the engine's
  internal `6`/`0` — the engine never models a tie-break-won set as literally reaching 7
  games, since the whole point of a tie-break is that games were tied 6-6), and the losing
  side's final tie-break point count (`prev.points_a` or `prev.points_b`, whichever is the
  loser) is attached as `tie_break_loser_points` for a `"7-6(5)"`-style display.
- An in-progress (not-yet-completed) trailing set is never included — the function only
  emits entries where a `sets_a`/`sets_b` increment was actually observed in the log.

`match_service.serialize_match_detail` calls this (loading the match's `ScoreEvent` rows, same
query shape as `_load_engine_for_match`) only when `match.status == COMPLETED`, and attaches
the result as `set_scores` in the API response. Nothing is persisted — it's recomputed from
the existing log on every read of a completed match, which is O(number of sets), i.e. at most
3, never a performance concern.

**Rationale**: This derivation is genuinely scoring-domain logic (it has to understand
tie-break semantics precisely, including a display convention — "7-6" — that doesn't literally
appear anywhere in the engine's internal state), so per Constitution Principle I it deserves
its own unit tests and its own home next to the engine it reads, not ad hoc arithmetic buried
in a FastAPI route or service function. Keeping it a pure function operating only on
`ScoreEvent`/`ScoreState` (no DB, no framework) means it can be tested exactly like the rest of
`001-scoring-engine` was (Constitution Principle I), and it never becomes a second source of
truth for score data (Principle II) since it's recomputed from the same append-only log every
time, not written once and trusted thereafter.

**Alternatives considered**:
- **Persist a `set_scores` JSON/array column on `Match`, written once in `end_match`**:
  rejected — introduces a write-time invariant ("this column always matches what the event log
  would derive") that has no enforcement mechanism if a future bug ever touches the event log
  after completion; deriving on read from the log that is already the sole source of truth
  avoids that entire class of drift bug, and at ≤3 sets per match the recomputation cost is
  negligible.
- **Full engine replay (call `award_point` for every event) to reconstruct set boundaries**:
  rejected — unnecessary. Every `ScoreEvent` row already stores its own `resulting_*`
  snapshot (data-model.md "Rehydration"), so a single linear scan comparing consecutive
  snapshots is sufficient; no need to replay through `ScoringEngine.award_point` at all for
  this derivation.

## #5: Spectator link for a nonexistent match

**Decision**: No new error shape. The spectator page calls the same `getMatch()` the
organizer's page already uses; on the existing 404 (`ApiError` with `status === 404`), it
renders a "Match not found" message, mirroring the organizer page's existing 404 handling
(`frontend/src/app/matches/[matchId]/page.tsx` already does exactly this today).

**Rationale**: Reuses an already-correct, already-tested behavior; no backend change needed.
