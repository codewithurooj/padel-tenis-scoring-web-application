---
id: 0001
title: Ratify project constitution
stage: constitution
date: 2026-07-01
surface: agent
model: claude-sonnet-5
feature: none
branch: master
user: fatimaurooj152@gmail.com
command: /sp.constitution
labels: ["constitution", "governance", "scoring-engine", "tdd"]
links:
  spec: null
  ticket: null
  adr: null
  pr: null
files:
 - .specify/memory/constitution.md
tests:
 - none (documentation-only change)
---

## Prompt

/sp.constitution

  Project: Padel Tennis Scoring Web Application — a live match-scoring web app for
  friendly/casual padel matches. Organizer taps buttons to add points; the app
  automatically computes games, sets, and match winner using tennis-style scoring
  (15/30/40, Deuce/Advantage, tie-break at 6-6). Scores are never manually editable.

  Define these principles:

  1. Test-First Development (NON-NEGOTIABLE)
     TDD is mandatory for all business logic, especially the scoring engine.
     Red-Green-Refactor strictly enforced: write a failing test for a scoring rule
     before writing the implementation. The scoring engine (points -> games -> sets
     -> match, deuce, tie-break, undo) must be pure, framework-agnostic logic with
     exhaustive unit test coverage of every rule and edge case listed in the spec
     (deuce looping, tie-break win-by-2, undo during tie-break, match-ended lockout).

  2. Programmatic Score Integrity
     Scores are NEVER directly editable by any user. Every score change must occur
     through a defined action (point/undo/pause/end) that is validated and computed
     by the scoring engine, and logged as an immutable score_event for audit and undo.

  3. Simplicity / No Over-Engineering (NON-NEGOTIABLE)
     Build only what the current spec requires. No microservices, no message
     queues (Kafka/Redpanda), no Kubernetes, no vector databases, no AI/LLM
     integration, no auth system beyond what v1 needs. Player stats, leaderboards,
     tournament management, and export-as-image are explicitly out of scope for v1
     and must not be pre-built or scaffolded.

  4. Approved Technology Stack
     Frontend: Next.js (App Router) + TypeScript + Tailwind CSS.
     Backend: FastAPI + SQLModel + pytest.
     Database: PostgreSQL (Neon Serverless).
     Real-time/refresh-safe state: WebSockets via FastAPI, or polling — no external
     event-streaming infra.
     Hosting: Vercel (frontend), Render (backend).
     Any deviation from this stack requires an ADR before implementation.

  5. Mobile-First, Zero-Friction UX
     The Live Scoring screen is the primary surface and must be usable one-handed
     on a phone by a non-technical user mid-match. State must survive page refresh
     and app backgrounding. No screen may require more than 2 taps to record a point.

  6. Integration & Contract Testing
     Any API contract between frontend and backend (match creation, live score
     fetch/update, undo) requires a contract test. State transitions crossing the
     scoring-engine boundary require integration tests, not just unit tests.

  Governance: this constitution supersedes ad-hoc implementation choices. Any
  architecturally significant decision (e.g., how real-time sync works, how undo
  history is stored) requires an ADR before code is written. Amendments require
  updating this file with a version bump and a Sync Impact Report.

  Ratification date: 2026-07-01.

## Response snapshot

Read the existing `.specify/memory/constitution.md` template (all placeholders unfilled) and
the dependent templates (`plan-template.md`, `spec-template.md`, `tasks-template.md`) to check
for constitution-specific references — none needed edits since their Constitution Check gates
are generic/derived. Confirmed no `.specify/templates/commands/*.md` directory or README/
quickstart docs exist in this repo. Filled the constitution template with the six user-supplied
principles (Test-First Development, Programmatic Score Integrity, Simplicity / No
Over-Engineering, Approved Technology Stack, Mobile-First Zero-Friction UX, Integration &
Contract Testing), added two supporting sections ("Development Workflow & Quality Gates" and
"Out of Scope (v1)"), and a Governance section covering amendment procedure and ADR triggers.
Set version to 1.0.0 (initial ratification), ratified/amended 2026-07-01. Prepended a Sync
Impact Report HTML comment documenting the version bump, added sections, and template-sync
status. Overwrote `.specify/memory/constitution.md`.

## Outcome

- ✅ Impact: Project constitution ratified at v1.0.0 with 6 core principles, workflow/quality
  gates, an explicit v1 out-of-scope list, and governance/amendment rules.
- 🧪 Tests: none (documentation-only change; no code affected)
- 📁 Files: .specify/memory/constitution.md (rewritten from template)
- 🔁 Next prompts: `/sp.specify` to draft the first feature spec (likely the scoring engine /
  live scoring screen); `/sp.adr` if the real-time sync mechanism or undo-history storage model
  is decided before implementation.
- 🧠 Reflection: No prior constitution version existed, so this was a template fill rather than
  an amendment; no conflicting content to reconcile with dependent templates.

## Evaluation notes (flywheel)

- Failure modes observed: none
- Graders run and results (PASS/FAIL): N/A (no automated grader configured for constitution stage)
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): N/A
