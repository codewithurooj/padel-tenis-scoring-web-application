---
id: 0006
title: Undo storage model ADR
stage: misc
date: 2026-07-02
surface: agent
model: claude-sonnet-5
feature: 001-scoring-engine
branch: 001-scoring-engine
user: fatimaurooj152@gmail.com
command: /sp.adr
labels: ["adr", "scoring-engine", "undo", "architecture"]
links:
  spec: specs/001-scoring-engine/spec.md
  ticket: null
  adr: history/adr/0001-undo-history-storage-model.md
  pr: null
files:
 - history/adr/0001-undo-history-storage-model.md
tests:
 - none (documentation-only change)
---

## Prompt

Undo/history storage model: per-event state snapshots

## Response snapshot

User confirmed (via the /sp.plan ADR-suggestion prompt) that the undo/history storage
model decision from the just-completed `001-scoring-engine` plan should be documented,
since the constitution explicitly names "undo/history storage model" as an example of an
architecturally significant decision requiring an ADR before implementation.

Ran `check-prerequisites.ps1 -Json` (with `SPECIFY_FEATURE=001-scoring-engine`) to
confirm plan.md/research.md/data-model.md were available. Found no `create-adr.sh`/`.ps1`
script exists in this repo (only PowerShell scripts for setup-plan, check-prerequisites,
create-new-feature, update-agent-context) and no `history/adr/` directory yet, so fell
back to agent-native creation per the documented fallback flow: read
`.specify/templates/adr-template.md`, allocated ADR-0001 (first ADR in the repo), created
`history/adr/` and wrote the filled file directly.

Applied the three-part significance test (all TRUE): Impact — long-term consequence for
how undo is implemented and how the future match-management persistence layer maps to it;
Alternatives — three genuinely different approaches existed (replay-from-zero,
reverse/decrement logic, delta storage); Scope — cross-cutting, since it constrains both
the engine's internal `ScoreEvent` shape (FR-012) and the API contract
(`contracts/scoring-engine-interface.md`) that `002-match-management` depends on.

Documented the accepted decision (per-event full `ScoreState` snapshots, O(1) pop-based
undo, no inverse/decrement logic, no replay-on-every-undo) with concrete positive/negative
consequences (O(1) and boundary-safe vs. linear memory growth and snapshot redundancy) and
three rejected alternatives with rationale (replay-from-zero: O(n) per undo with no
current need; reverse/decrement: doubles scoring-logic surface area, violates Principle
I's "avoid regression-prone inverse logic" concern; delta storage: reintroduces the same
replay/reduce complexity Alternative A already ruled out). Explicitly scoped the ADR to
this feature's in-memory model only — how `002-match-management` persists events to a DB
is left as that feature's own decision.

## Outcome

- ✅ Impact: The undo/history storage model is now a permanent, reviewable architectural record (ADR-0001) rather than an implicit choice buried in research.md, satisfying the constitution's explicit ADR requirement for this decision before implementation begins.
- 🧪 Tests: none — documentation-only change.
- 📁 Files: history/adr/0001-undo-history-storage-model.md
- 🔁 Next prompts: /sp.tasks to generate the dependency-ordered implementation task list for 001-scoring-engine, now that both the plan and its one architecturally significant decision are documented.
- 🧠 Reflection: No create-adr script exists in this repo's `.specify/scripts/` (bash or PowerShell) — every ADR creation in this repo will need the same agent-native fallback until one is added; worth flagging as a gap similar to the missing `create-phr.sh`.

## Evaluation notes (flywheel)

- Failure modes observed: `.specify/scripts/` has no ADR-creation script (bash or PowerShell) despite `.claude/commands/sp.adr.md` referencing `create-adr.sh` — a repeat of the earlier gap seen with `create-phr.sh`/`create-new-feature.ps1` in this environment.
- Graders run and results (PASS/FAIL): Significance checklist (Impact/Alternatives/Scope) — PASS (all three true); ADR content checklist (clustered decision, ≥1 alternative with rationale, explicit pros/cons, concise-but-detailed) — PASS.
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): Add a `create-adr.ps1` script mirroring `setup-plan.ps1`'s ID-allocation pattern so future `/sp.adr` runs don't need the agent-native fallback.
