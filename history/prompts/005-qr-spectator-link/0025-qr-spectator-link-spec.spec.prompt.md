---
id: 0025
title: QR code spectator link feature spec
stage: spec
date: 2026-07-08
surface: agent
model: claude-sonnet-5
feature: 005-qr-spectator-link
branch: 005-qr-spectator-link
user: codewithurooj
command: /sp.specify
labels: [spec, qr-code, spectator-link, sharing]
links:
  spec: specs/005-qr-spectator-link/spec.md
  ticket: null
  adr: null
  pr: null
files:
 - specs/005-qr-spectator-link/spec.md
 - specs/005-qr-spectator-link/checklists/requirements.md
tests:
 - none (spec stage; no tests run)
---

## Prompt

in your other terminal:

  ---
  Feature: QR Code for Spectator Link

  Add a QR code to the Live Scoring screen that a phone camera can scan to instantly open that match's spectator link — as an addition alongside the
  existing "Copy spectator link" button, not a replacement for it.

  Rules:
  - The QR code encodes the exact same spectator URL that the existing copy-link button already produces (same match, same read-only spectator view built in
  spec 003).
  - The QR code is visible directly on the Live Scoring screen, next to/near the copy-link button — no extra click needed to reveal it.
  - Scanning the QR code requires no login/account, consistent with how the spectator link already works today.
  - This is purely an organizer-facing convenience for sharing the match — it does not appear on the Spectator view itself, and it doesn't create any new
  backend data or endpoints (the spectator link it encodes already exists).
  - Out of scope: no QR codes for anything else (e.g. no "join as player" QR, no QR-based login) — this is only for read-only match sharing, per the
  original requirements doc.

  Independent test: Start a match, open the Live Scoring screen, scan the displayed QR code with a phone camera, and confirm it opens the correct match's
  spectator view showing the live score.

## Response snapshot

Before creating the branch, verified the working tree was clean and confirmed the prior 004-serve-indicator feature's work was safely committed (`7804b07`) and merged into `main` (evidently done by the user in their other terminal, as their prompt referenced) — no data loss risk. Checked for existing QR/spectator-link branches or specs directories (none found), then ran `create-new-feature.ps1 -Number 5 -ShortName "qr-spectator-link"`, which created branch `005-qr-spectator-link` and `specs/005-qr-spectator-link/spec.md` (same cosmetic PowerShell parameter-binding error as prior features occurred after the branch/file were already created — non-blocking, consistent with the known pattern).

Read the existing `CopySpectatorLinkButton.tsx` to ground the spec in the real URL construction (`${window.location.origin}/matches/${matchId}/watch`) already used today, confirming the QR feature is purely an additive client-side rendering of that same string — no new data needed.

Wrote the spec with 2 prioritized user stories: P1 (organizer displays and shares a QR code, spectator scans with no login) and P2 (each match's QR code is distinct and resolves only to its own match — a correctness safety net for organizers running multiple concurrent matches). 3 edge cases (completed matches, small screens, offline QR rendering since it's a pure client-side string encoding). 8 functional requirements covering visibility, URL parity with the existing copy-link button, placement, no-login, spectator-view exclusion, no new backend surface, per-match uniqueness, and explicit out-of-scope exclusions (no join-as-player QR, no QR login). Omitted the Key Entities section per template guidance since no new data entities are introduced. Documented 3 assumptions (client-side generation, standard sizing/contrast, same URL structure as the existing button) rather than using any [NEEDS CLARIFICATION] markers — the user's feature description was unusually complete, leaving no scope-significant ambiguity. Generated the quality checklist — all 16 items pass on first validation.

## Outcome

- ✅ Impact: Feature spec ready for `/sp.clarify` (optional, no markers remain) or `/sp.plan`.
- 🧪 Tests: none (spec stage).
- 📁 Files: `specs/005-qr-spectator-link/spec.md`, `specs/005-qr-spectator-link/checklists/requirements.md`.
- 🔁 Next prompts: `/sp.plan` to design the client-side QR generation approach (likely a small new npm dependency for QR rendering, since this repo currently has no QR library — a decision `/sp.plan`'s research phase should surface explicitly given Constitution Principle IV requires new-dependency deviations to be deliberate).
- 🧠 Reflection: This is a much smaller, more self-contained feature than 004 — no scoring-engine involvement, no schema changes, purely a frontend addition reusing an existing URL. The main open technical question for planning is which QR-rendering approach to use (canvas-based client library vs. SVG), since the repo has no existing precedent for this like it did for the derived-module pattern in 004.

## Evaluation notes (flywheel)

- Failure modes observed: Same cosmetic `create-new-feature.ps1` parameter-binding error as features 003/004 (non-blocking, branch/spec still created correctly before the error).
- Graders run and results (PASS/FAIL): Spec quality checklist — PASS (16/16, first pass).
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): none needed for this stage.
