# ADR-0002: Scoring Action Idempotency Model (Point Award + Undo)

> **Scope**: Document decision clusters, not individual technology choices. Group related decisions that work together (e.g., "Frontend Stack" not separate ADRs for framework, styling, deployment).

- **Status:** Accepted
- **Date:** 2026-07-02
- **Feature:** 002-match-management
- **Context:** The Live Scoring screen is used one-handed, mid-match, on mobile connections
  where a tap's HTTP request can legitimately be retried by the client (timeout, flaky
  network) without the organizer knowing whether the first attempt landed. Spec FR-012
  requires that a retried point-award request "MUST be safe to resend without corrupting
  the score state" — it must neither silently drop the action nor double-apply it. The
  Edge Cases section calls this out explicitly, and the same retry-safety concern applies
  symmetrically to "Undo last point" (User Story 3), since a mis-tap or retry on undo is
  just as capable of corrupting a live match as a duplicated point. The `001-scoring-engine`
  package itself has no concept of request identity — `award_point`/`undo` are plain
  mutating calls with no idempotency key parameter (see
  `specs/001-scoring-engine/contracts/scoring-engine-interface.md`) — so this decision is
  entirely about how `002-match-management`'s persistence layer wraps the engine to make
  retries safe, and it affects the schema of every scoring endpoint and its test suite.

<!-- Significance checklist (ALL must be true to justify this ADR)
     1) Impact: Long-term consequence for architecture/platform/security?
     2) Alternatives: Multiple viable options considered with tradeoffs?
     3) Scope: Cross-cutting concern (not an isolated detail)?
     If any are false, prefer capturing as a PHR note instead of an ADR. -->

## Decision

- **Idempotency key**: Every mutating scoring request (`POST /matches/{id}/points`,
  `POST /matches/{id}/undo`) carries a client-generated `client_request_id` (UUID),
  generated once per user tap and reused unchanged across any retry of that same tap.
- **Point award**: `client_request_id` is stored directly on the `ScoreEvent` row created
  by that request, with a unique constraint on `(match_id, client_request_id)`. A retried
  request that hits the constraint returns the already-persisted resulting state instead of
  calling `ScoringEngine.award_point` again.
- **Undo**: Because `undo` *removes* the last `ScoreEvent` row rather than adding one, the
  same row-level unique constraint cannot carry the undo's idempotency key. Instead, a
  small `AppliedUndoRequest(match_id, client_request_id, resulting_sequence)` marker table
  records that a given undo request was already applied and what sequence position it left
  the log at. A retried undo request that matches an existing marker returns the recorded
  resulting state instead of popping another event.
- **Transaction boundary**: For both actions, the idempotency check, the event log
  mutation (insert or delete), and the `Score` row overwrite happen in one DB transaction,
  so a crash mid-request cannot leave the idempotency marker and the actual state out of
  sync.
- **Scope boundary**: This ADR governs only the persistence-layer retry-safety mechanism in
  `002-match-management`. It does not change `001-scoring-engine`'s public interface or
  in-memory behavior in any way — the engine remains request-identity-agnostic by design.

## Consequences

### Positive

- **FR-012 satisfied without touching the engine**: Retry safety is added entirely at the
  persistence boundary, keeping `001-scoring-engine` pure and unaware of HTTP/network
  concerns, consistent with that feature's own contract ("no persistence methods... this is
  002's responsibility").
- **No distributed coordination needed**: A unique DB constraint (points) and a small
  marker table (undo) are both simple, single-database mechanisms — no message queue,
  distributed lock, or external idempotency service, consistent with Constitution
  Principle III (Simplicity).
- **Symmetric guarantee, asymmetric mechanism, single test pattern**: Both endpoints offer
  the same client-facing guarantee ("safe to retry with the same `client_request_id`"),
  so the frontend's retry logic is identical for both actions even though the backend
  storage differs.
- **Auditable**: Both mechanisms leave a durable record of which client-generated action ids
  were already applied, which is useful for debugging duplicate-tap reports from real
  matches.

### Negative

- **Two idempotency mechanisms instead of one**: Point-award idempotency lives on
  `ScoreEvent` itself; undo idempotency lives in a separate table. This asymmetry is a
  direct consequence of undo being a *delete* rather than an *insert*, and means engineers
  must remember two different lookup patterns when touching either endpoint, rather than one
  uniform "check this one idempotency table for both" rule.
- **Extra table for a single-purpose concern**: `AppliedUndoRequest` exists solely to make
  undo retry-safe; it has no other use in the domain model. Accepted because the
  alternative (below) either loses correctness or adds more complexity, not because it is
  free.
- **Idempotency markers accumulate**: Neither `ScoreEvent.client_request_id` values nor
  `AppliedUndoRequest` rows are ever pruned in v1. Acceptable at the casual-match scale this
  feature targets (spec Scale/Scope); would need a retention policy if match volume grew
  much larger, which is explicitly out of scope for v1.

## Alternatives Considered

- **Alternative A — Soft-delete `ScoreEvent` on undo instead of hard-delete**: Mark the
  last event as `undone_by_request_id` rather than deleting it, so the same
  `(match_id, client_request_id)` unique-constraint trick from point-award could cover undo
  too, avoiding a second table. Rejected because it complicates every other read path
  (rehydration, history, "last event" queries) with an extra `WHERE NOT undone` filter
  forever, trading a one-time schema decision for a permanent query-complexity tax —
  a worse trade than one small marker table (Principle III).
- **Alternative B — No server-side idempotency; rely on the client disabling buttons
  during in-flight requests**: Rejected outright — this was already ruled out in
  `research.md` #1 and restated here because it's the most tempting "no backend change"
  option. It does not protect against genuine network-layer retries (a request that times
  out client-side but was actually received and processed by the server), which is exactly
  the failure mode the spec's Edge Cases section names.
- **Alternative C — Single generic `idempotency_keys(match_id, client_request_id, action_type, response_snapshot)` table for all actions (point, undo, pause, resume, end)**: A uniform mechanism for every mutating endpoint, not just point/undo. Rejected for v1 as premature generalization — pause/resume/end are simple status-flips with no plausible double-apply corruption risk (pausing twice is a no-op state-wise, not a corruption), so building a generic idempotency framework for actions that don't need it violates Principle III. This alternative remains available to adopt later if a future action does need the same guarantee, without having to unwind the point/undo-specific mechanisms decided here.

## References

- Feature Spec: specs/002-match-management/spec.md (FR-012, Edge Cases)
- Implementation Plan: specs/002-match-management/plan.md (Constitution Check — Principle I/II/VI rows)
- Research: specs/002-match-management/research.md (Decisions #1, #2)
- Data Model: specs/002-match-management/data-model.md (`ScoreEvent`, `AppliedUndoRequest`, "Rehydration")
- API Contract: specs/002-match-management/contracts/openapi.yaml (`/matches/{matchId}/points`, `/matches/{matchId}/undo`)
- Related ADRs: ADR-0001 (Undo/History Storage Model) — that ADR governs the in-memory snapshot model inside `001-scoring-engine`; this ADR governs the separate concern of making the *persisted* wrapper around that engine safe to retry.
- Evaluator Evidence: history/prompts/002-match-management/0009-match-management-plan.plan.prompt.md
