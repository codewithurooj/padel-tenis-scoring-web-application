---
id: 0027
title: QR spectator link task breakdown
stage: tasks
date: 2026-07-08
surface: agent
model: claude-sonnet-5
feature: 005-qr-spectator-link
branch: 005-qr-spectator-link
user: codewithurooj
command: /sp.tasks
labels: [tasks, qr-code, spectator-link, tdd, frontend-only]
links:
  spec: specs/005-qr-spectator-link/spec.md
  ticket: null
  adr: null
  pr: null
files:
 - specs/005-qr-spectator-link/tasks.md
tests:
 - none (tasks stage; no tests run — test tasks specified for implementation phase)
---

## Prompt

/sp.tasks (no additional arguments)

## Response snapshot

Ran `check-prerequisites.ps1 -Json` (FEATURE_DIR resolved, AVAILABLE_DOCS: research.md, data-model.md, quickstart.md — no contracts/, consistent with plan.md's "no API contract changes"). Generated `tasks.md` with 12 tasks across 5 phases, organized by the two user stories from spec.md (US1 organizer display/share P1, US2 per-match correctness P2):

- **Phase 1 (Setup, T001)**: add the `qrcode.react` dependency.
- **Phase 2 (Foundational, T002-T004, blocking)**: TDD the shared `buildSpectatorUrl(matchId)` helper first (T002 failing test, T003 implementation), then refactor the existing `CopySpectatorLinkButton` to use it (T004) — this alone already strengthens FR-002's guarantee even before the QR component exists.
- **Phase 3 (US1, T005-T007)**: component test for the new `SpectatorQrCode`, then the component itself, then wiring it into the Live Scoring header next to the copy-link button.
- **Phase 4 (US2, T008-T009)**: mostly a regression-test task (T008) since per-match correctness already falls out of the pure-function design from Phase 2/3 — T009 explicitly notes "no new implementation needed" rather than inventing busywork, mirroring how 004's US2 phase was mostly verification.
- **Phase 5 (Polish, T010-T012)**: extend the existing spectator "no mutating controls" test to also assert no QR code renders there (FR-005), run quickstart.md manually, run the full frontend suite + eslint.

Noted a dependency nuance in the Dependencies section: US2's test task (T008) is written into the same file US1 creates (`SpectatorQrCode.test.tsx`), so while its *correctness guarantee* is architecturally independent (no separate implementation code), it's practically sequenced after US1's T006. Verified via grep that all 12 tasks match the required `- [ ] T### [P?] [Story?] Description` checklist format with concrete file paths.

## Outcome

- ✅ Impact: `tasks.md` ready for execution via `/sp.implement`.
- 🧪 Tests: none run this stage; 5 of 12 tasks are test tasks (T002, T005, T008, T010, T011) specified to be written/run per Constitution Principle I and the plan's test strategy.
- 📁 Files: `specs/005-qr-spectator-link/tasks.md`.
- 🔁 Next prompts: `/sp.implement` to execute the task list — this is a small, fast feature (12 tasks, frontend-only, no DB/API surface) so implementation should be quick relative to 004.
- 🧠 Reflection: This task list is noticeably leaner than 004's (12 vs 20 tasks) because the feature itself is smaller in every dimension — no schema, no API, no scoring-engine logic — and because the plan's "extract a shared helper" decision (research.md #2) collapses what could have been duplicated logic into one Foundational-phase task that both stories then just consume.

## Evaluation notes (flywheel)

- Failure modes observed: none — `check-prerequisites.ps1` ran cleanly.
- Graders run and results (PASS/FAIL): Task format validation — PASS (all 12 tasks grep-verified against the required checklist pattern).
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): none needed.
