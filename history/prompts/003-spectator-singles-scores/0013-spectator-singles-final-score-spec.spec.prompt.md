---
id: 0013
title: Spectator singles final score spec
stage: spec
date: 2026-07-05
surface: agent
model: claude-sonnet-5
feature: 003-spectator-singles-scores
branch: 003-spectator-singles-scores
user: codewithurooj
command: /sp.specify
labels: ["spectator-view", "singles-matches", "final-score-breakdown", "spec"]
links:
  spec: specs/003-spectator-singles-scores/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/003-spectator-singles-scores/spec.md
  - specs/003-spectator-singles-scores/checklists/requirements.md
tests:
  - none (spec-authoring stage; no code changes)
---

## Prompt

Feature: Spectator viewing, singles match support, and final score breakdown

  This is a new feature building on top of the completed 002-match-management
  work (reuses the existing scoring engine, Match/Team/Player/Score data model,
  and API). Three capabilities:

  1. Spectator live view
     - Anyone with a shareable link/URL for a match can open a read-only view
       of the live score on their own device.
     - This view has no scoring buttons (no point/undo/pause/end controls) —
       it only displays the current score.
     - It must update automatically as the scorer updates the real score,
       without the spectator needing to manually refresh the page.
     - Works for matches that are ongoing or paused; once a match is
       completed, the same link can show the final result.

  2. Singles (1v1) match support
     - Currently Create Match always requires 2 players per team (doubles).
     - Add the ability to create a match with 1 player per team instead of 2
       (singles), alongside the existing doubles option.
     - Scoring logic itself does not change — it's already team-based — but
       the Create Match form and all match displays (live scoring, match
       lists, match details) must correctly show either 1 or 2 player names
       per team depending on how the match was created.

  3. Final score breakdown on match end
     - When a match is completed, show the full final score breakdown (all
       set scores, e.g. "6-4, 7-5"), not just which team won.
     - This should appear on the Live Scoring page once the match ends, and
       wherever completed matches are displayed (e.g. Past Matches list/detail).

## Response snapshot

Ran the `/sp.specify` workflow for a new feature building on the completed
`002-match-management`. Determined the next global feature number (3, following
001/002) and short name `spectator-singles-scores`; ran
`create-new-feature.ps1 -Number 3 -ShortName "spectator-singles-scores"`, which
created branch `003-spectator-singles-scores`, copied the spec template, and
switched the working tree onto the new branch (the script errored on a
PowerShell parameter-binding quirk after checkout, so the `history/prompts/003-...`
directory it normally auto-creates was missing — created it manually).

Wrote `specs/003-spectator-singles-scores/spec.md` with:
- A "Relationship to 002-match-management" section explicitly noting this feature
  revisits 002's FR-013 (spectator deferred to "v2" — this is it) and FR-016 (no
  live sync — now added specifically for the new spectator view, not the
  organizer's own page), while 002's FR-015 (no auth) carries forward unchanged.
- 3 prioritized user stories: P1 Spectator live view, P2 Singles match support,
  P3 Final score breakdown on match end — each independently testable.
- 14 functional requirements (FR-001–FR-014), a Key Entities section noting the
  Team→Player relationship must support 1 or 2 players (currently always 2), and
  5 measurable/tech-agnostic success criteria (SC-001–SC-005).
- No [NEEDS CLARIFICATION] markers: evaluated several candidate ambiguities
  (spectator auth model, live-update mechanism, tie-break set notation, mixed
  team sizes) and found each had a reasonable, low-risk default rather than a
  genuine multi-interpretation scope fork — documented all of them in an
  Assumptions section instead of blocking on user input.

Created and validated `specs/003-spectator-singles-scores/checklists/requirements.md`
against the spec — all items passed on the first pass, no iteration needed.

## Outcome

- ✅ Impact: New feature spec ready for `/sp.clarify` (optional, given zero
  markers) or directly `/sp.plan`.
- 🧪 Tests: none (spec stage; no code written).
- 📁 Files: `specs/003-spectator-singles-scores/spec.md`,
  `specs/003-spectator-singles-scores/checklists/requirements.md`.
- 🔁 Next prompts: `/sp.plan` to design the spectator-view sync mechanism, the
  singles/doubles data-model change (Player cardinality), and the set-breakdown
  derivation from the ScoreEvent log.
- 🧠 Reflection: worth flagging explicitly to the user that this spec reopens
  two prior "deferred to v2" / "no live sync" decisions from 002, since those
  were reached via an interactive `/sp.clarify` session last time — good to
  confirm the user still wants that reversal before planning.

## Evaluation notes (flywheel)

- Failure modes observed: `create-new-feature.ps1` threw a PowerShell parameter-
  binding error ("positional parameter cannot be found that accepts argument
  'prompts'") after successfully checking out the branch and creating the spec
  file, but before creating the `history/prompts/<branch>/` directory. Root
  cause not fully diagnosed (likely a quoting/here-string edge case with the
  multiline `-ShortName`/description combination); worked around by creating the
  directory manually. Worth a smaller repro if this recurs.
- Graders run and results (PASS/FAIL): requirements.md checklist — PASS (all
  items, first iteration).
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): if the script error recurs, try
  passing the feature description via a temp file / `-FeatureDescription` array
  instead of a single here-string variable to isolate the parameter-binding
  cause.
