---
id: 0022
title: Serve indicator implementation plan
stage: plan
date: 2026-07-08
surface: agent
model: claude-sonnet-5
feature: 004-serve-indicator
branch: 004-serve-indicator
user: codewithurooj
command: /sp.plan
labels: [plan, serve-indicator, scoring-engine, data-model, doubles-ordering]
links:
  spec: specs/004-serve-indicator/spec.md
  ticket: null
  adr: null
  pr: null
files:
 - specs/004-serve-indicator/plan.md
 - specs/004-serve-indicator/research.md
 - specs/004-serve-indicator/data-model.md
 - specs/004-serve-indicator/contracts/score-state-delta.md
 - specs/004-serve-indicator/quickstart.md
 - CLAUDE.md
tests:
 - none (plan stage; no tests run)
---

## Prompt

/sp.plan (no additional arguments)

## Response snapshot

Ran `setup-plan.ps1 -Json` to scaffold `plan.md` from the template. Explored the existing scoring engine (`backend/src/scoring_engine/{engine,models,set_history}.py`), match-management services (`match_service.py`, `scoring_service.py`), API schemas (`schemas.py`), DB models (`player.py`, `team.py`), openapi contract, and frontend (`api-client.ts`, `LiveScoreboard.tsx`, live-scoring `page.tsx`, spectator `watch/page.tsx`) to ground the plan in real code rather than assumptions.

Key design decisions captured in `research.md`:
1. New purely-additive module `scoring_engine/serve.py` with `derive_current_server(events, is_doubles)`, following the exact precedent of `set_history.py` — replays the `ScoreEvent` log (not just current `ScoreState`) because cumulative games-played-so-far can't be reconstructed from `ScoreState` alone once a set has completed and games reset to 0-0. This also gives undo-correctness for free, with no undo-specific server logic needed.
2. Rotation formulas: singles `slot = g mod 2`, doubles `slot = g mod 4` (A1→B1→A2→B2), tie-break `slot = (base + ceil(p/2)) mod N` where `base` is the slot that would have served next ordinarily and `p` is tie-break points already played — verified by hand against the user's 1-point-then-2-points rule.
3. Confirmed via Explore-agent research that `Player.id` is a random `uuid.uuid4()` and the current player-retrieval query has no `ORDER BY`, so doubles "Player 1 vs Player 2" is currently undefined/fragile at the DB layer. Decision: add a `slot: int` column to `Player`, written at creation from submission order, read back via `order_by(Player.slot)` — one additive column, no new table, one new Alembic migration.
4. `is_doubles` is derived from `len(team_a_players) == 2` (already the codebase's existing singles/doubles signal via `CreateMatchRequest`'s 1-2 player validation) — distinct from `scoring_engine.models.MatchType` (which is BEST_OF_1/BEST_OF_3, an unrelated axis).
5. API surface: extend the existing `ScoreState`/`ScoreStateSchema` (already nested in every `MatchDetail` response) with one new `server: {team, player_name}` field — no new endpoint, so FR-004 (no manual override) is structurally guaranteed by omission.
6. Frontend: modify only the shared `LiveScoreboard.tsx` component (already rendered by both the organizer's Live Scoring page and the Spectator `watch` page) — one change automatically gives both screens parity, satisfying FR-006/FR-007/FR-009 without a spectator-specific code path.

Wrote `data-model.md` (Player.slot schema addition + ServerSlot/ServerSchema derived concepts), `contracts/score-state-delta.md` (documents the additive `ScoreState.server` field across all MatchDetail-returning endpoints, plus contract-test extension points), and `quickstart.md` (6 manual verification scenarios: singles rotation, doubles rotation across a set boundary, tie-break 1-then-2, no-manual-override check, undo correctness, post-completion display). Filled `plan.md`'s Technical Context (reusing the existing Python 3.11/FastAPI/SQLModel backend and TypeScript/Next.js frontend, no new dependencies) and ran the full Constitution Check against all 6 principles — all PASS, no Complexity Tracking entries needed. Ran `update-agent-context.ps1 -AgentType claude`, which updated `CLAUDE.md`'s "Active Technologies"/"Recent Changes" sections.

## Outcome

- ✅ Impact: Design artifacts complete and ready for `/sp.tasks` to generate the dependency-ordered task list.
- 🧪 Tests: none (plan stage) — test strategy specified (`tests/unit/test_serve.py` mirroring `test_set_history.py`, plus contract/integration test extensions) for the implementation phase.
- 📁 Files: `specs/004-serve-indicator/{plan.md,research.md,data-model.md,quickstart.md,contracts/score-state-delta.md}`, `CLAUDE.md` (auto-updated by agent-context script).
- 🔁 Next prompts: `/sp.tasks` to generate `tasks.md`; consider `/sp.adr` for the "durable doubles player ordering via event-log-replay serve derivation" decision (see Reflection).
- 🧠 Reflection: This plan surfaces one architecturally-relevant decision worth flagging to the user for an ADR — the combination of (a) deriving server purely from event-log replay rather than adding engine state, and (b) introducing a new durable `Player.slot` column to fix a previously-implicit/fragile ordering. Both have real alternatives that were considered and rejected for specific reasons (see research.md #1 and #3). Per CLAUDE.md's three-part ADR test (impact/alternatives/scope), this is borderline-significant; flagged to user rather than auto-created.

## Evaluation notes (flywheel)

- Failure modes observed: none this stage — `setup-plan.ps1` and `update-agent-context.ps1` both ran cleanly (unlike the prior `create-new-feature.ps1` cosmetic error at spec stage).
- Graders run and results (PASS/FAIL): Constitution Check — PASS on all 6 principles, documented inline in plan.md.
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): none needed.
