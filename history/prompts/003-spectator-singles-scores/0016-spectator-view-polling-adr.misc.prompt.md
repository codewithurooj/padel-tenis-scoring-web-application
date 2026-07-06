---
id: 0016
title: Spectator view polling ADR
stage: misc
date: 2026-07-05
surface: agent
model: claude-sonnet-5
feature: 003-spectator-singles-scores
branch: 003-spectator-singles-scores
user: codewithurooj
command: /sp.adr spectator-view-polling-strategy
labels: ["adr", "spectator-view", "polling", "real-time-sync"]
links:
  spec: specs/003-spectator-singles-scores/spec.md
  ticket: null
  adr: history/adr/0003-spectator-view-polling-strategy.md
  pr: null
files:
  - history/adr/0003-spectator-view-polling-strategy.md
tests:
  - none (documentation-only)
---

## Prompt

Run /sp.adr spectator-view-polling-strategy first, then proceed to implement, starting with
US1 (spectator view) as the MVP. Checkpoint after each user story like we did for 002.

## Response snapshot

Ran the `/sp.adr` workflow for the polling-vs-WebSockets decision flagged at the end of
`/sp.plan`. Confirmed `plan.md` exists (required gate) and checked `history/adr/` for
existing ADRs (0001 undo/history storage model, 0002 scoring idempotency model — neither
overlaps). Applied the significance test (impact: yes — precedent for all future real-time
work; alternatives: yes — WebSockets/SSE/no-sync all genuinely considered; scope:
cross-cutting — governs how live state works project-wide, not an isolated detail) —
qualifies for an ADR.

No `create-adr.sh`/`.ps1` script exists in this repo (mirroring the earlier discovery that
`create-phr.sh` also doesn't exist) — fell back to reading `.specify/templates/adr-template.md`
directly and an existing ADR (0002) for house style, then wrote
`history/adr/0003-spectator-view-polling-strategy.md` by hand: Accepted status, decision
(client-side ~3s polling against the existing unmodified `GET /matches/{matchId}`, explicitly
scoped to not affect 002's FR-016 no-live-sync rule for organizer tabs), consequences
(positive: zero new infra, reuses tested code path; negative: ~3s staleness is possible,
polling cost scales with spectator count, sets a precedent), and three alternatives
(WebSockets, SSE, no-live-update-at-all) each with an explicit rejection rationale.

## Outcome

- ✅ Impact: ADR-0003 accepted and on record before any implementation code is written,
  satisfying the constitution's Governance requirement for real-time-sync decisions.
- 🧪 Tests: none (documentation-only stage).
- 📁 Files: `history/adr/0003-spectator-view-polling-strategy.md` (new).
- 🔁 Next prompts: proceed directly to implementing User Story 1 (spectator view, T001–T006
  from tasks.md), with a checkpoint report after each user story per the user's explicit
  instruction, mirroring how 002-match-management was delivered.
- 🧠 Reflection: the `create-adr.sh` script's absence (like `create-phr.sh` earlier this
  session) suggests this repo's `.specify/scripts/bash/` directory was never populated —
  only the PowerShell equivalents and templates exist. Worth remembering to go straight to the
  template + agent-native file write for both ADRs and PHRs in this repo rather than
  attempting the shell script first each time.

## Evaluation notes (flywheel)

- Failure modes observed: none — significance test passed cleanly, no over-granular ADR risk
  (this is a single cohesive decision cluster, not several atomic ones) and no missing
  alternatives.
- Graders run and results (PASS/FAIL): significance checklist — PASS (impact, alternatives,
  scope all true); ADR completeness checklist — PASS (decision documents a cross-cutting
  choice, ≥1 alternative with rationale for each, explicit pros/cons, concise).
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): n/a
