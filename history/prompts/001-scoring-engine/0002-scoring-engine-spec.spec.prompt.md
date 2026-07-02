---
id: 0002
title: Scoring engine spec
stage: spec
date: 2026-07-01
surface: agent
model: claude-sonnet-5
feature: 001-scoring-engine
branch: 001-scoring-engine
user: fatimaurooj152@gmail.com
command: /sp.specify
labels: ["spec", "scoring-engine", "tdd", "undo"]
links:
  spec: specs/001-scoring-engine/spec.md
  ticket: null
  adr: null
  pr: null
files:
 - specs/001-scoring-engine/spec.md
 - specs/001-scoring-engine/checklists/requirements.md
tests:
 - none (spec-only change; tests to be authored during /sp.plan and /sp.tasks per TDD principle)
---

## Prompt

/sp.specify

  Feature: scoring-engine

  Build the core padel match scoring logic: a pure state machine that tracks
  points, games, sets, and match winner using tennis-style scoring rules, with
  full undo support. This feature has no UI — it is the engine that the
  match-management feature's Live Scoring screen will call.

  User Stories (priority order):

  1. (P1) As a match organizer, when I award a point to a team, the system
     automatically recalculates that team's point display (Love/15/30/40),
     detects Deuce/Advantage when applicable, and detects when a game is won
     (first to 4 points equivalent, win by 2), so I never have to do scoring
     math myself.
     Independent test: feed a sequence of point-awarded events into the engine
     and assert the resulting point/game state at each step, including a full
     deuce -> advantage -> deuce -> advantage -> game-won loop.

  2. (P1) As a match organizer, when a team wins enough games, the system
     detects the set is won (first to 6 games, win by 2) and increments that
     team's set count, resetting games for the next set. If games reach 6-6,
     the system switches into tie-break mode instead of continuing normal
     games.
     Independent test: drive the engine through game-win events to 6-4 (set
     won) and separately to 6-6 (tie-break triggered), asserting state after
     each.

  3. (P1) As a match organizer, during a tie-break, points are counted
     numerically (1, 2, 3...) instead of Love/15/30/40, first to 7 points and
     win by 2, and winning the tie-break wins the set (and resets to normal
     scoring for the next set, if any).
     Independent test: drive a tie-break to 7-5 (won) and to 8-6 after a
     6-6/7-7/8-8 extension, asserting correct win-by-2 behavior.

  4. (P1) As a match organizer, when a team wins the required number of sets
     (configurable: best of 1 or best of 3), the match ends and no further
     points can be recorded.
     Independent test: complete a best-of-3 match 2-1 in sets and assert the
     engine rejects further point-award actions once match status is
     "completed".

  5. (P2) As a match organizer, I can undo my last scoring action (point, game
     win, set win, or tie-break event) and the engine reverts to the exact
     prior state, however many times in a row, based on an ordered event log
     rather than simple decrement.
     Independent test: record a sequence of 10+ mixed events (including at
     least one game win, one deuce loop, and one tie-break point), undo 5 in a
     row, and assert state matches what it was 5 events back.

  Edge Cases (must be covered by tests):
  - Deuce reached multiple times in the same game (repeated deuce/advantage
    loops) before a winner is decided.
  - Undo requested when there is no prior event (no-op, does not error into
    an invalid state).
  - Undo requested in the middle of a tie-break (must correctly revert
    numeric tie-break points, not tennis-style points).
  - Undo that crosses a boundary (e.g., undoing the point that just won a
    game must revert both the game count AND restore the exact prior point
    score, including Deuce/Advantage state if applicable).
  - Point awarded after match status is already "completed" must be rejected.
  - Match configured for tie-break disabled: at 6-6 games, clarify what
    happens instead (see NEEDS CLARIFICATION below).

  Functional Requirements:
  - System MUST track points, games, and sets per team independently.
  - System MUST apply tennis-style point progression (Love/15/30/40) with
    Deuce and Advantage states when not in tie-break mode.
  - System MUST detect game win at 4+ points with a 2-point lead in normal
    scoring mode.
  - System MUST detect set win at 6+ games with a 2-game lead.
  - System MUST enter tie-break mode automatically at 6-6 games (only if
    tie-break is enabled for the match).
  - System MUST apply numeric point progression in tie-break mode, first to 7
    win by 2.
  - System MUST detect match win when a team reaches the configured number of
    required sets (1 for best-of-1, 2 for best-of-3).
  - System MUST reject any scoring action once the match is in "completed"
    status.
  - System MUST record every scoring action as an ordered, immutable event.
  - System MUST support undoing the most recent event and correctly restore
    all derived state (points, games, sets, tie-break mode) to its exact
    prior value.
  - System MUST NOT allow any direct mutation of scores outside of the
    point-award and undo actions.

  Key Entities:
  - MatchConfig: match type (best-of-1 / best-of-3), tie-break enabled flag.
  - ScoreState: current points, games, sets per team; tie-break mode flag;
    match status (ongoing/completed).
  - ScoreEvent: ordered, immutable record of an action (point awarded to
    team, with resulting derived state) used for undo and history.

  NEEDS CLARIFICATION:
  - What happens at 6-6 games if tie-break is disabled for the match? (Play
    advantage set until 2-game lead with no cap? Or some other rule?) Flag
    this explicitly for /sp.clarify.

  Success Criteria:
  - SC-001: Every scoring rule described in project-requirements.md section
    9 (Point/Game/Set/Match win logic) is covered by at least one passing
    automated test before implementation is considered done.
  - SC-002: 100% of the edge cases listed above have a corresponding test
    case.
  - SC-003: The engine has zero dependency on any UI or transport layer —
    it can be exercised entirely through pure function calls / an in-memory
    interface.
  - SC-004: Undo is correct for at least 20 consecutive undo operations in a
    single test scenario without state corruption.

## Response snapshot

Created branch `001-scoring-engine` and `specs/001-scoring-engine/spec.md` following the spec
template. Translated the 5 prioritized user stories (4×P1, 1×P2) into User Scenarios with
Given/When/Then acceptance scenarios, preserved all 6 edge cases verbatim, and expanded the
functional requirements into 17 testable FR-### items (point progression, deuce/advantage, game
win, set win, tie-break entry/scoring, match completion + lockout, immutable event log, undo
with full state restoration, no direct mutation, configurable best-of-1/3 and tie-break toggle).
Documented MatchConfig / ScoreState / ScoreEvent as Key Entities and carried forward SC-001..
SC-004 unchanged (already technology-agnostic and measurable).

The single flagged NEEDS CLARIFICATION item — behavior at 6-6 games when tie-break is disabled —
was resolved interactively via AskUserQuestion before finalizing the spec: the organizer chose
"Advantage set (no cap)" (play continues past 6-6 with normal games, no game-count cap, until a
team reaches a 2-game lead), over a capped-extension or sudden-death alternative. This is
recorded as FR-006 and in the spec's new Assumptions section, along with two other
implementation-scoping assumptions (single "point awarded" action drives all derived
transitions; engine is single-match-scoped with no persistence/networking concerns).

Generated `specs/001-scoring-engine/checklists/requirements.md` and validated the spec against
it — all Content Quality, Requirement Completeness, and Feature Readiness items pass with no
remaining [NEEDS CLARIFICATION] markers.

Note: the PowerShell `create-new-feature.ps1` script partially failed mid-run (branch checkout
and template copy succeeded, but it did not reach the `history/prompts/<branch>` directory
creation step). Completed the remaining setup (prompts directory, spec content, checklist, this
PHR) with agent-native file tools per the documented fallback flow.

## Outcome

- ✅ Impact: Feature spec for the core padel scoring engine is complete, unambiguous, and ready for `/sp.plan`.
- 🧪 Tests: none yet — TDD tests to be authored starting in `/sp.plan` / `/sp.tasks` per constitution Principle I.
- 📁 Files: specs/001-scoring-engine/spec.md; specs/001-scoring-engine/checklists/requirements.md
- 🔁 Next prompts: /sp.clarify (optional deeper pass) or /sp.plan to design the engine's internal architecture.
- 🧠 Reflection: The create-new-feature.ps1 script did not complete its final steps in this environment (unborn-HEAD repo, first feature); agent-native fallback closed the gap cleanly. Worth a follow-up look at the script's behavior on a repository with no prior commits.

## Evaluation notes (flywheel)

- Failure modes observed: create-new-feature.ps1 stopped before creating history/prompts/001-scoring-engine; root cause not fully isolated (possibly related to running in a repo with an unborn HEAD / no commits yet).
- Graders run and results (PASS/FAIL): Spec Quality Checklist — PASS (all items).
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): Re-run create-new-feature.ps1 in isolation after the repo has an initial commit to confirm whether unborn HEAD was the actual cause.
