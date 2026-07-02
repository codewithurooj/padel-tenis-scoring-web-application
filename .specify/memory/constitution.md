<!--
Sync Impact Report
- Version change: TEMPLATE → 1.0.0 (initial ratification)
- Modified principles: n/a (first fill of template placeholders)
- Added sections:
  - I. Test-First Development (NON-NEGOTIABLE)
  - II. Programmatic Score Integrity
  - III. Simplicity / No Over-Engineering (NON-NEGOTIABLE)
  - IV. Approved Technology Stack
  - V. Mobile-First, Zero-Friction UX
  - VI. Integration & Contract Testing
  - Development Workflow & Quality Gates
  - Out of Scope (v1)
  - Governance
- Removed sections: none (template placeholders only)
- Templates requiring updates:
  - ✅ .specify/templates/plan-template.md (Constitution Check gate is generic/derived — no edit needed)
  - ✅ .specify/templates/spec-template.md (no constitution-specific placeholders — no edit needed)
  - ✅ .specify/templates/tasks-template.md (generic phase structure already supports TDD/contract-test task types — no edit needed)
  - ⚠ .specify/templates/commands/*.md — directory does not exist in this repo (commands live under .claude/commands/); nothing to sync
  - ⚠ README.md / docs/quickstart.md — not present in this repo; nothing to sync
- Follow-up TODOs: none
-->

# Padel Tennis Scoring Web Application Constitution

## Core Principles

### I. Test-First Development (NON-NEGOTIABLE)

TDD is mandatory for all business logic, especially the scoring engine. Red-Green-Refactor
MUST be strictly enforced: a failing test for a scoring rule MUST be written before its
implementation. The scoring engine (points → games → sets → match, deuce, tie-break, undo)
MUST be pure, framework-agnostic logic with exhaustive unit test coverage of every rule and
edge case defined in the spec, including but not limited to: deuce looping, tie-break win-by-2,
undo during tie-break, and match-ended lockout.

**Rationale**: Scoring correctness is the entire value proposition of the product. A scoring
bug silently corrupts trust in every match it touches, and scoring logic is complex enough
(deuce loops, tie-break thresholds, undo across state boundaries) that regressions are easy to
introduce without a safety net.

### II. Programmatic Score Integrity

Scores are NEVER directly editable by any user, through any interface (UI, API, or direct
database access in normal operation). Every score change MUST occur through a defined action
(point, undo, pause, end) that is validated and computed exclusively by the scoring engine, and
MUST be logged as an immutable `score_event` for audit and undo.

**Rationale**: A live score is only trustworthy if it can always be reconstructed from an
auditable, append-only history rather than ad-hoc edits. This also makes undo, replay, and
future audit/debug tooling possible without additional design work.

### III. Simplicity / No Over-Engineering (NON-NEGOTIABLE)

Build only what the current spec requires. No microservices, no message queues (Kafka/
Redpanda), no Kubernetes, no vector databases, no AI/LLM integration, and no auth system beyond
what v1 needs. Player stats, leaderboards, tournament management, and export-as-image are
explicitly out of scope for v1 (see "Out of Scope (v1)" below) and MUST NOT be pre-built or
scaffolded.

**Rationale**: This is a live scoring tool for casual matches, not a platform. Speculative
infrastructure and unused abstractions slow down delivery of the one thing that matters
(accurate, zero-friction live scoring) and add maintenance burden with no current payoff.

### IV. Approved Technology Stack

- **Frontend**: Next.js (App Router) + TypeScript + Tailwind CSS.
- **Backend**: FastAPI + SQLModel + pytest.
- **Database**: PostgreSQL (Neon Serverless).
- **Real-time/refresh-safe state**: WebSockets via FastAPI, or polling — no external
  event-streaming infrastructure.
- **Hosting**: Vercel (frontend), Render (backend).

Any deviation from this stack requires an ADR before implementation.

**Rationale**: A fixed, pre-approved stack keeps v1 delivery focused and removes recurring
technology debates. Deviations are still possible but must be deliberate and documented, not
incidental.

### V. Mobile-First, Zero-Friction UX

The Live Scoring screen is the primary surface and MUST be usable one-handed on a phone by a
non-technical user mid-match. State MUST survive page refresh and app backgrounding. No screen
MUST require more than 2 taps to record a point.

**Rationale**: The organizer is scoring a live match with one hand while playing or spectating.
Any friction (lost state on refresh, multi-step point entry) directly degrades the core use
case and will cause users to abandon the app mid-match.

### VI. Integration & Contract Testing

Any API contract between frontend and backend (match creation, live score fetch/update, undo)
requires a contract test. State transitions crossing the scoring-engine boundary (e.g.,
API → engine → persisted `score_event`) require integration tests, not just unit tests.

**Rationale**: Unit tests validate the scoring engine in isolation, but most real-world bugs in
this kind of app occur at the boundaries — serialization mismatches, race conditions on
concurrent updates, or refresh/reconnect edge cases. Contract and integration tests catch what
unit tests structurally cannot.

## Development Workflow & Quality Gates

- Every pull request MUST verify compliance with the Core Principles above before merge.
- Scoring engine changes MUST include passing unit tests for every rule/edge case touched,
  written before the implementation change (Principle I).
- Any change to a frontend/backend API contract MUST include or update its contract test
  (Principle VI) in the same change.
- Complexity that appears to violate Principle III (Simplicity) MUST be justified in the
  relevant plan's Complexity Tracking section or rejected.
- Architecturally significant decisions (real-time sync mechanism, undo/history storage model,
  any stack deviation) MUST be captured in an ADR before implementation begins.

## Out of Scope (v1)

The following are explicitly excluded from v1 and MUST NOT be pre-built, scaffolded, or
partially implemented "for later":

- Player statistics and history
- Leaderboards or rankings
- Tournament/bracket management
- Export-as-image or other media export
- Any authentication/authorization beyond what v1 strictly requires
- Any infrastructure listed as prohibited under Principle III

Reintroducing any of these requires a new spec and, if architecturally significant, an ADR.

## Governance

This constitution supersedes ad-hoc implementation choices. All PRs and reviews MUST verify
compliance with the Core Principles; any complexity or deviation MUST be explicitly justified
(e.g., in a plan's Complexity Tracking section) or rejected.

Any architecturally significant decision — including but not limited to how real-time sync
works, how undo history is stored, or any deviation from the Approved Technology Stack
(Principle IV) — requires an ADR before code is written. ADRs are suggested by the agent and
created only with explicit user consent, per the project's `/sp.adr` workflow.

Amendments to this constitution require:
1. Updating this file with the specific principle/section changed.
2. A version bump per semantic versioning:
   - **MAJOR**: Backward-incompatible governance/principle removals or redefinitions.
   - **MINOR**: New principle/section added or materially expanded guidance.
   - **PATCH**: Clarifications, wording, or typo fixes with no semantic change.
3. A Sync Impact Report (HTML comment at the top of this file) describing the change and any
   templates/artifacts that were reviewed or updated as a result.

Compliance is reviewed at each `/sp.plan` Constitution Check gate and again after Phase 1
design, before implementation tasks are generated.

**Version**: 1.0.0 | **Ratified**: 2026-07-01 | **Last Amended**: 2026-07-01
