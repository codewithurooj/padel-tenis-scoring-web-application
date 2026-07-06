---
id: 0014
title: Spectator singles final score plan
stage: plan
date: 2026-07-05
surface: agent
model: claude-sonnet-5
feature: 003-spectator-singles-scores
branch: 003-spectator-singles-scores
user: codewithurooj
command: /sp.plan
labels: ["spectator-view", "singles-matches", "final-score-breakdown", "plan", "polling", "no-migration"]
links:
  spec: specs/003-spectator-singles-scores/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/003-spectator-singles-scores/plan.md
  - specs/003-spectator-singles-scores/research.md
  - specs/003-spectator-singles-scores/data-model.md
  - specs/003-spectator-singles-scores/contracts/openapi.yaml
  - specs/003-spectator-singles-scores/quickstart.md
  - CLAUDE.md
tests:
  - none (planning stage; no code changes)
---

## Prompt

(No additional user input — `/sp.plan` invoked with an empty argument, applying to the
already-drafted spec.md for 003-spectator-singles-scores.)

## Response snapshot

Ran `.specify/scripts/powershell/setup-plan.ps1 -Json` to scaffold `plan.md` and get paths.
Read spec.md, the constitution, 002-match-management's plan.md/data-model.md/contracts as
prior art, and the actual current code (`backend/src/models/player.py`,
`backend/src/services/match_service.py`, `backend/src/scoring_engine/{models,engine}.py`,
`frontend/src/components/LiveScoreboard.tsx`, `frontend/src/lib/api-client.ts`,
`frontend/src/app/matches/[matchId]/page.tsx`) to ground every design decision in what
actually exists today rather than assumptions.

Key decisions (full rationale in research.md):
1. **Real-time spectator updates**: client-side polling (~3s) against the existing, already
   public `GET /matches/{matchId}` — no WebSockets, no new endpoint. Flagged as ADR-eligible
   per the constitution's Governance section even though Principle IV already permits either
   option.
2. **Read-only enforcement**: a structurally separate frontend route
   (`matches/[matchId]/watch/page.tsx`) that never imports any mutating `api-client` function,
   rather than a `readOnly` prop on the shared page — smaller blast radius for the read-only
   guarantee spec.md's Edge Cases demand.
3. **Singles/doubles**: discovered `Player` cardinality was never a DB constraint (only
   service-layer-enforced in 002) — so singles support needs **zero migration**. Relaxes
   `CreateMatchRequest` array bounds from exactly-2 to 1-or-2, with a same-length-across-teams
   validation rule; team size is inferred from actual `Player` row count, never a separate
   stored field.
4. **Final score breakdown**: traced `engine.py`'s exact reset semantics (games reset to 0-0
   in the *same* transition that increments `sets_a`/`sets_b`, and tie-break-won sets never
   literally reach games=7 internally) to design `derive_set_scores` — a new pure function in
   `backend/src/scoring_engine/set_history.py` (engine itself untouched) that reconstructs
   each completed set's game score, including the "7-6(5)" tie-break display convention, from
   the already-persisted `ScoreEvent` log. Not persisted; recomputed on every read of a
   completed match.

Wrote plan.md (Technical Context, Constitution Check — full PASS/N/A, Project Structure with
concrete file-level diffs against 002, empty Complexity Tracking), research.md (5 numbered
decisions with alternatives), data-model.md (documents the Player cardinality relaxation and
the derived, non-persisted SetScore concept), contracts/openapi.yaml (full current contract:
relaxed CreateMatchRequest/MatchDetail bounds, new SetScore schema, notes that GET
/matches/{matchId} is reused unmodified for spectator polling), and quickstart.md (manual
walkthrough for all three capabilities). Ran `update-agent-context.ps1 -AgentType claude`,
which appended this feature's tech stack to CLAUDE.md's Active Technologies section.

## Outcome

- ✅ Impact: Full Phase 0/1 planning artifacts ready for `/sp.tasks`. Notably, the plan
  establishes that this entire feature requires **zero Alembic migrations and zero new
  backend endpoints** — both singles support and the spectator view reuse existing,
  unmodified persistence and API surface.
- 🧪 Tests: none (planning stage).
- 📁 Files: plan.md, research.md, data-model.md, contracts/openapi.yaml, quickstart.md (all
  new under specs/003-spectator-singles-scores/); CLAUDE.md (agent context auto-updated).
- 🔁 Next prompts: `/sp.tasks` to generate the dependency-ordered task list from these
  artifacts. Before that, per constitution Governance, surface the polling-vs-WebSockets
  real-time-sync decision as an ADR suggestion (consent-gated, not auto-created).
- 🧠 Reflection: reading the actual `engine.py` reset logic before designing the set-breakdown
  derivation was essential — the naive assumption (games_a/games_b snapshot at the
  set-clinching event holds the final score) is wrong; the reset happens in the same
  transition, so the derivation must reference the *previous* event's snapshot instead. Worth
  remembering for any future scoring-adjacent read-model work.

## Evaluation notes (flywheel)

- Failure modes observed: none this stage.
- Graders run and results (PASS/FAIL): Constitution Check — PASS/N/A (all 6 principles),
  no Complexity Tracking entries needed.
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): n/a
