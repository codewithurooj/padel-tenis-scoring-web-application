# ADR-0003: Spectator View Real-Time Sync Strategy (Client-Side Polling)

> **Scope**: Document decision clusters, not individual technology choices. Group related decisions that work together (e.g., "Frontend Stack" not separate ADRs for framework, styling, deployment).

- **Status:** Accepted
- **Date:** 2026-07-05
- **Feature:** 003-spectator-singles-scores
- **Context:** 003-spectator-singles-scores introduces a read-only spectator view that must
  reflect the organizer's points, pauses, resumes, and match-end "without the spectator
  manually reloading the page" (spec.md FR-004). 002-match-management's Constitution
  Principle IV already names two constitution-approved options for "real-time/refresh-safe
  state": WebSockets via FastAPI, or polling — so no new stack dependency is at stake. But the
  constitution's Governance section explicitly calls out "how real-time sync works" as
  requiring an ADR before implementation regardless of which approved option is chosen,
  because it's a decision that shapes how every future feature touching live state must be
  built, and 002-match-management's own FR-016 had previously ruled out any real-time push
  sync at all (organizer tabs only reload manually) — this feature is the first time the app
  introduces automatic live updates for any surface, so the mechanism chosen here becomes the
  template for future real-time work, not just a detail of this one screen.

<!-- Significance checklist (ALL must be true to justify this ADR)
     1) Impact: Long-term consequence for architecture/platform/security?
     2) Alternatives: Multiple viable options considered with tradeoffs?
     3) Scope: Cross-cutting concern (not an isolated detail)?
     If any are false, prefer capturing as a PHR note instead of an ADR. -->

## Decision

- **Mechanism**: Client-side polling. The spectator page
  (`frontend/src/app/matches/[matchId]/watch/page.tsx`) calls the existing, unmodified
  `GET /matches/{matchId}` endpoint on a fixed `setInterval` (~3 seconds) using the same
  `getMatch()` function from `frontend/src/lib/api-client.ts` that the organizer's page
  already uses.
- **No new backend endpoint, no new transport**: No WebSocket server, no Server-Sent Events
  stream, no message broker. The backend is completely unaware that polling is happening —
  it just serves the same `GET` it already served for the organizer's own reloads in 002.
- **Scope boundary**: This decision governs only the spectator view's live-update mechanism.
  The organizer's own Live Scoring page is explicitly unaffected — 002's FR-016 ("no
  real-time push sync between tabs/sessions") continues to apply there; only the new
  spectator surface gets automatic updates.
- **Interval choice**: ~3 seconds, sized to comfortably clear spec.md's SC-002 target (a
  spectator sees a new point within ~5 seconds) while keeping request volume trivial at this
  app's casual/friendly-match scale (a handful of spectators per match, not a broadcast
  audience).

## Consequences

### Positive

- **Zero new infrastructure**: No connection-lifecycle code (reconnect/backoff/heartbeat), no
  new hosting concern for persistent connections on Render, no change to how the frontend is
  deployed on Vercel (where long-lived WebSocket connections from serverless/edge functions
  are awkward to operate). This is a direct win for Constitution Principle III (Simplicity).
- **Reuses a fully-tested code path**: The spectator view calls the exact same `getMatch()` /
  `GET /matches/{matchId}` that 002's 74 backend tests and e2e suite already exercise
  extensively — no new contract, no new serialization shape, no new failure mode to test from
  scratch.
- **Symmetric with the organizer's reload model**: Conceptually, the spectator view is "the
  organizer's reload-on-demand behavior, automated on a timer" rather than a fundamentally
  different sync paradigm — easy to reason about and explain.
- **Meets the stated latency bar with margin**: A ~3s interval comfortably satisfies the ~5s
  SC-002 target without needing to be aggressively tuned.

### Negative

- **Not truly real-time**: Up to ~3 seconds of staleness is possible (vs. near-instant push
  with WebSockets/SSE). Explicitly acceptable — spec.md's Assumptions section already frames
  the live-update requirement as "within a few seconds," not sub-second, for a casual scoring
  app, not a professional broadcast product.
- **Polling cost scales with spectator count**: Each open spectator tab independently polls
  every ~3s. At this app's stated scale (a handful of spectators per match) this is
  negligible; it would need revisiting (likely moving to WebSockets/SSE at that point) if the
  product ever grew toward a broadcast-style audience of many simultaneous spectators per
  match — explicitly out of scope for this decision and this app's current scale.
- **Sets the precedent other features will likely follow**: Because this is the first
  real-time-ish surface in the app, future features needing live updates will reasonably look
  to this ADR as precedent. If a future feature genuinely needs sub-second latency or very
  high spectator counts, it will need its own ADR to deviate from polling rather than silently
  diverging.

## Alternatives Considered

- **WebSockets via FastAPI**: Rejected for this feature's scale. Requires per-spectator
  connection lifecycle management (reconnect on drop, backoff, heartbeat/keepalive), more
  operational care deploying a stateful, long-lived-connection service on Render, and buys
  materially lower latency than a ~5s target requires for a casual live-scoring app. This
  remains the natural upgrade path if spectator scale or latency requirements change
  materially in the future.
- **Server-Sent Events (SSE)**: Rejected — a one-way push mechanism that's simpler than full
  WebSockets but still an unusual pattern requiring careful timeout/proxy-buffering handling
  on both Vercel (frontend hosting) and Render (backend hosting), for no material latency
  benefit over polling at this app's scale. Adds real implementation and testing surface
  (connection drop/resume semantics) that polling entirely avoids.
- **No live update at all (manual reload only, matching 002's FR-016 for organizer tabs)**:
  Rejected — this is precisely the capability the feature was requested for ("It must update
  automatically... without the spectator needing to manually refresh the page," spec.md User
  Story 1). Manual-reload-only would fail the feature's core acceptance criteria.

## References

- Feature Spec: specs/003-spectator-singles-scores/spec.md (FR-004, SC-002, User Story 1)
- Implementation Plan: specs/003-spectator-singles-scores/plan.md (Technical Context —
  Performance Goals/Constraints; Constitution Check — Principle IV row and Governance note)
- Research: specs/003-spectator-singles-scores/research.md (Decision #1)
- Related ADRs: none directly — this is the first real-time-sync decision in the project.
  002-match-management's FR-016 (no live push sync for organizer tabs) remains in force and is
  explicitly not superseded by this ADR, which is scoped only to the new spectator surface.
- Evaluator Evidence: history/prompts/003-spectator-singles-scores/0014-spectator-singles-final-score-plan.plan.prompt.md
