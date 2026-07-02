---
id: 0010
title: Scoring idempotency ADR
stage: misc
date: 2026-07-02
surface: agent
model: claude-sonnet-5
feature: 002-match-management
branch: 002-match-management
user: fatimaurooj152@gmail.com
command: /sp.adr
labels: ["adr", "match-management", "idempotency", "persistence"]
links:
  spec: specs/002-match-management/spec.md
  ticket: null
  adr: history/adr/0002-scoring-action-idempotency-model.md
  pr: null
files:
 - history/adr/0002-scoring-action-idempotency-model.md
tests:
 - none (ADR documentation only; no code changed)
---

## Prompt

Point/undo idempotency mechanism for match scoring actions

## Response snapshot

Ran `/sp.adr` for `002-match-management`. `check-prerequisites.ps1 -Json` confirmed
`research.md`, `data-model.md`, `contracts/`, and `quickstart.md` were all present from the
just-completed `/sp.plan` run. No `.specify/scripts/*/create-adr.*` script exists in this
repo, so followed the agent-native fallback: read `.specify/templates/adr-template.md` and
the existing `history/adr/0001-undo-history-storage-model.md` for house style, then wrote
`history/adr/0002-scoring-action-idempotency-model.md` directly (next sequential ID after
0001).

Applied the significance test to the single decision cluster surfaced during planning: the
point-award idempotency mechanism (`client_request_id` unique-constrained on `ScoreEvent`)
and the undo idempotency mechanism (separate `AppliedUndoRequest` marker table, since undo
deletes rather than inserts a row) — clustered as one ADR ("Scoring Action Idempotency
Model") rather than two, since they exist to satisfy the same FR-012 retry-safety
requirement and are two halves of one design conversation, not independent decisions that
could evolve separately. Passed all three checks: impacts how every scoring endpoint and
its tests are structured (impact), had three real alternatives considered (soft-delete
instead of hard-delete on undo, no server-side idempotency at all, a single generic
idempotency-keys table for all actions including pause/resume/end), and is cross-cutting
across the API layer, service layer, and schema (scope).

Documented Decision/Consequences/Alternatives per the template, explicitly noting the
asymmetry between the two mechanisms (insert-based unique constraint vs. a delete-tracking
marker table) as a named negative consequence rather than glossing over it, and linked back
to ADR-0001 to clarify the scope boundary between that ADR (in-memory engine snapshot model)
and this one (persisted retry-safety wrapper around the engine).

## Outcome

- ✅ Impact: One new ADR (ADR-0002) capturing the idempotency design before `/sp.tasks` turns it into concrete implementation tasks, satisfying the constitution's "architecturally significant decisions... require an ADR before implementation begins" governance rule.
- 🧪 Tests: none — documentation-only change.
- 📁 Files: history/adr/0002-scoring-action-idempotency-model.md
- 🔁 Next prompts: /sp.tasks to generate the dependency-ordered task list for 002-match-management, which should now sequence the `AppliedUndoRequest` table and `client_request_id` unique constraint as explicit early tasks per this ADR.
- 🧠 Reflection: Clustering point-award and undo idempotency into a single ADR (rather than two, or none) matched the "decision clusters, not atomic choices" guidance in the template — they're one design conversation with one shared rationale (FR-012) even though the storage mechanics differ.

## Evaluation notes (flywheel)

- Failure modes observed: none — repo had no create-adr script, but the existing ADR-0001 provided a clear style reference so the agent-native fallback produced a consistent result without needing clarification.
- Graders run and results (PASS/FAIL): Significance checklist — PASS (impact: yes: alternatives: 3 listed with rationale; scope: cross-cutting across API/service/schema). Template completeness — PASS (no unresolved {{PLACEHOLDER}} markers).
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): If this repo starts accumulating more ADRs, consider adding a `.specify/scripts/*/create-adr.*` script (mirroring `create-phr`) so ID allocation isn't manual/eyeballed against the existing directory listing.
