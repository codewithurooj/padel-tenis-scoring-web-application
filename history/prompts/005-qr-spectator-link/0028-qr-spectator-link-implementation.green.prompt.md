---
id: 0028
title: QR spectator link implementation
stage: green
date: 2026-07-08
surface: agent
model: claude-sonnet-5
feature: 005-qr-spectator-link
branch: 005-qr-spectator-link
user: codewithurooj
command: /sp.implement
labels: [implementation, qr-code, spectator-link, tdd, frontend-only]
links:
  spec: specs/005-qr-spectator-link/spec.md
  ticket: null
  adr: null
  pr: null
files:
 - frontend/package.json
 - frontend/tests/unit/spectator-url.test.ts
 - frontend/src/lib/spectator-url.ts
 - frontend/src/components/CopySpectatorLinkButton.tsx
 - frontend/tests/unit/SpectatorQrCode.test.tsx
 - frontend/src/components/SpectatorQrCode.tsx
 - frontend/src/app/matches/[matchId]/page.tsx
 - frontend/tests/unit/SpectatorPage.test.tsx
 - specs/005-qr-spectator-link/tasks.md
tests:
 - frontend/tests/unit/spectator-url.test.ts (new, 2 tests)
 - frontend/tests/unit/SpectatorQrCode.test.tsx (new, 2 tests)
 - frontend/tests/unit/SpectatorPage.test.tsx (extended, 1 new test — FR-005)
---

## Prompt

/sp.implement (no additional arguments)

## Response snapshot

Ran `check-prerequisites.ps1 -Json -RequireTasks -IncludeTasks`, confirmed the requirements checklist (16/16 PASS), and worked through all 12 tasks in `tasks.md`, marking each `[X]`:

**Setup (T001)**: `npm install qrcode.react` — added as a runtime dependency; confirmed via `npm audit` that its moderate-severity findings are unrelated to this package (pre-existing).

**Foundational (T002-T004, strict TDD)**: Wrote `spectator-url.test.ts` first, confirmed RED (`Failed to resolve import`), then implemented `buildSpectatorUrl(matchId)` in `frontend/src/lib/spectator-url.ts` — a one-line extraction of the URL construction already in `CopySpectatorLinkButton.tsx`. Refactored that button to call the shared helper, making FR-002's "exact same URL" guarantee structural.

**US1 (T005-T007)**: Wrote `SpectatorQrCode.test.tsx` (mocking `qrcode.react`'s `QRCodeSVG` via the same `vi.mock` pattern already used in `SpectatorPage.test.tsx`), confirmed RED, then implemented `SpectatorQrCode.tsx` — a small presentational component rendering `<QRCodeSVG value={buildSpectatorUrl(matchId)} size={44} .../>` inside a white rounded chip (for contrast against the dark header theme, using the app's actual `--color-ink-950` hex as the foreground color). Wired it into the Live Scoring header (`matches/[matchId]/page.tsx`) directly beside the existing `CopySpectatorLinkButton` — a 2-line diff (one import, one JSX element).

**US2 (T008-T009)**: Extended the same test file with a per-match-distinctness assertion (two different `matchId`s produce two different `value` props). No separate implementation needed, as planned — correctness falls out of T003/T006's pure-function design.

**Polish (T010-T012)**: Extended `SpectatorPage.test.tsx` with a new test asserting no QR code renders on the spectator route (FR-005), passing immediately since the watch page never imports the new component. Ran the full suite (9/9 pass across 3 files), `tsc --noEmit` (clean), and `eslint` on every file this feature touched (clean) — found one pre-existing, unrelated `react-hooks/set-state-in-effect` lint finding in `page.tsx` several lines from this feature's 2-line diff; left it alone as out of scope. Then went further than the task list strictly required: started the actual backend (`uvicorn`, against the already-running Postgres from the prior session) and frontend (`next dev`) servers, created two real matches via the API, and visually verified in a live browser — the QR code renders immediately in the header with no extra tap, a zoomed screenshot confirms a well-formed scannable pattern, a second match's QR is visibly different from the first (per-match distinctness), and the spectator view for that second match shows neither the QR code nor the copy-link button anywhere. Stopped both dev servers afterward. Not independently re-verified: an actual physical phone-camera scan (no device available in this environment) and the completed-match/narrow-viewport scenarios specifically — both are logically guaranteed by the code (the component takes no status/viewport-conditional logic) but weren't separately screenshotted.

## Outcome

- ✅ Impact: All 12 tasks completed and verified, including live-browser confirmation beyond what automated tests alone could show (actual QR rendering, actual visual distinctness between two real matches, actual absence from the spectator route).
- 🧪 Tests: 9/9 frontend unit tests pass (4 new: 2 for `buildSpectatorUrl`, 2 for `SpectatorQrCode`; 1 extended in `SpectatorPage.test.tsx`). `tsc --noEmit` clean. `eslint` clean on all authored/modified files.
- 📁 Files: see `files:` above — 8 files touched, all in `frontend/` (no backend involvement whatsoever, matching the spec's explicit "no new backend data or endpoints").
- 🔁 Next prompts: This feature is complete and ready for the user to review/merge. No blocked tasks this time (unlike 004, this environment already had Docker/Postgres running from the prior session, so no infrastructure gap).
- 🧠 Reflection: The "extract a shared helper first" decision from planning (research.md #2) paid off exactly as expected — by the time the QR component existed, per-match correctness was already guaranteed by construction rather than needing to be separately implemented, which is why US2 was purely a regression-test task.

## Evaluation notes (flywheel)

- Failure modes observed: none in the implementation itself. One pre-existing, unrelated lint finding was discovered (not caused by this change) and correctly left unfixed rather than scope-creeping into an unrelated `useEffect` pattern.
- Graders run and results (PASS/FAIL): Frontend unit suite — PASS (9/9). `tsc --noEmit` — PASS. `eslint` on touched files — PASS. Live browser verification — PASS (QR visibility, per-match distinctness, spectator-view absence all visually confirmed against a real running backend/DB).
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): none needed — this feature's small, frontend-only scope meant the TDD/implementation/verification cycle completed in one pass with no rework.
