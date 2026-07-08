---
id: 0021
title: Serve indicator feature spec
stage: spec
date: 2026-07-08
surface: agent
model: claude-sonnet-5
feature: 004-serve-indicator
branch: 004-serve-indicator
user: codewithurooj
command: /sp.specify
labels: [spec, serve-indicator, scoring-engine, doubles, singles, tie-break]
links:
  spec: specs/004-serve-indicator/spec.md
  ticket: null
  adr: null
  pr: null
files:
 - specs/004-serve-indicator/spec.md
 - specs/004-serve-indicator/checklists/requirements.md
tests:
 - none (spec stage; no tests run)
---

## Prompt

/sp.specify (or you can just say "go" and I'll run it for you):

  ---
  Feature: Serve Indicator

  Add a serve indicator to the Live Scoring screen and Spectator view showing which player is currently serving.

  Rules to implement:
  - Singles: serve alternates between the two players every game (Player A serves game 1, Player B serves game 2, and so on).
  - Doubles: serve rotates through all 4 players in a fixed order across games — Team A's Player 1 serves game 1, Team B's Player 1 serves game 2, Team A's
  Player 2 serves game 3, Team B's Player 2 serves game 4, then the cycle repeats. So each team's own two players alternate serving turns whenever it's that
  team's game to serve.
  - Tie-break: serve alternates every 2 points, except the very first point of the tie-break (only 1 point), continuing the same player rotation order
  established during the set.
  - The organizer should NOT be able to manually pick who serves — it's fully derived automatically from game/point count, same as the rest of the scoring
  engine (no manual override, to avoid mistakes).
  - Undo must correctly roll back whose serve it is, consistent with undoing points/games elsewhere.
  - Spectators should see the same serve indicator as the organizer (read-only).

  Scope note: this is a display + scoring-engine addition (derive current server from existing game/point counters) — no new database tables expected,
  similar to how the tie-break/score logic already works.

## Response snapshot

Created branch `004-serve-indicator` and `specs/004-serve-indicator/spec.md` via `create-new-feature.ps1` (number 4, short-name `serve-indicator`; confirmed no prior branches/specs existed for this short-name). Explored the existing scoring engine (`backend/src/scoring_engine/models.py`) and match-management data model (`backend/src/models/{match,team,player}.py`, `services/match_service.py`, `api/schemas.py`, `frontend/src/lib/api-client.ts`) via an Explore agent to ground the spec in real entities: confirmed no serve/server concept exists anywhere today, and that doubles player order within a team is only implicit (insertion order, no `order_by` on retrieval — a fragile gap FR-011 calls out for planning).

Wrote the spec with 3 prioritized user stories (organizer sees server P1, spectator sees same server P2, undo restores correct server P3), edge cases, 11 functional requirements (FR-001–FR-011) covering singles alternation, doubles 4-player rotation, tie-break 1-then-2 alternation, no manual override, undo consistency, and spectator parity (reusing the existing 3s poll cadence from `watch/page.tsx`). Resolved two technical ambiguities via reasonable defaults instead of blocking on clarification: (1) serve rotation is cumulative across set boundaries within a match, per standard tennis/padel convention, and (2) doubles Player 1/2 designation follows team-entry order, matching existing data shape. Documented both explicitly in a new Assumptions section rather than leaving [NEEDS CLARIFICATION] markers, since defensible defaults exist. Generated the quality checklist at `specs/004-serve-indicator/checklists/requirements.md` — all items pass on first validation, no markers remained.

## Outcome

- ✅ Impact: Feature spec ready for `/sp.clarify` (optional, since no markers remain) or `/sp.plan`.
- 🧪 Tests: none (spec stage).
- 📁 Files: `specs/004-serve-indicator/spec.md`, `specs/004-serve-indicator/checklists/requirements.md`.
- 🔁 Next prompts: `/sp.plan` to design the scoring-engine server-derivation logic and API/UI surfacing; consider `/sp.clarify` first if the Assumptions section's defaults need explicit user sign-off before planning.
- 🧠 Reflection: The `create-new-feature.ps1` invocation threw a cosmetic parameter-binding error after already completing branch creation and spec file scaffolding (likely PowerShell here-string tokenization of the multi-line description); core outputs (branch, spec.md, specs dir) were verified present despite the error, and the `history/prompts/004-serve-indicator/` directory had to be created manually since the script's JSON-output step never ran.

## Evaluation notes (flywheel)

- Failure modes observed: PowerShell script `create-new-feature.ps1` errored ("positional parameter cannot be found that accepts argument 'prompts'") on a multi-line here-string description despite ultimately succeeding at its core file/branch operations; the bash PHR script referenced in CLAUDE.md (`.specify/scripts/bash/create-phr.sh`) does not exist in this repo (only `.specify/scripts/powershell/` exists), so PHR creation fell back to the agent-native template flow.
- Graders run and results (PASS/FAIL): Spec quality checklist — PASS (all items, first pass).
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): When passing multi-line feature descriptions to `create-new-feature.ps1`, pass as a single-line string (join with spaces) rather than a here-string to avoid the parameter-binding error.
