---
id: 0026
title: QR spectator link implementation plan
stage: plan
date: 2026-07-08
surface: agent
model: claude-sonnet-5
feature: 005-qr-spectator-link
branch: 005-qr-spectator-link
user: codewithurooj
command: /sp.plan
labels: [plan, qr-code, spectator-link, frontend-only]
links:
  spec: specs/005-qr-spectator-link/spec.md
  ticket: null
  adr: null
  pr: null
files:
 - specs/005-qr-spectator-link/plan.md
 - specs/005-qr-spectator-link/research.md
 - specs/005-qr-spectator-link/data-model.md
 - specs/005-qr-spectator-link/quickstart.md
 - CLAUDE.md
tests:
 - none (plan stage; no tests run)
---

## Prompt

/sp.plan (no additional arguments)

## Response snapshot

Ran `setup-plan.ps1 -Json` to scaffold `plan.md`. Confirmed via `frontend/package.json` that the project has zero QR-related dependencies today (only `next`/`react`/`react-dom` as runtime deps), and re-read `CopySpectatorLinkButton.tsx` to ground the plan in the exact existing URL construction (`` `${window.location.origin}/matches/${matchId}/watch` ``).

Key decisions captured in `research.md`:
1. Add `qrcode.react` as one new frontend dependency — renders inline SVG entirely client-side (no network call), rejecting both a hand-rolled QR encoder (reinvents a nontrivial algorithm, violates Simplicity) and a third-party QR image API (would leak match URLs to a third party and violate the "no new network requests"/offline-capable requirements).
2. Extract the existing inline URL construction into a shared `buildSpectatorUrl(matchId)` helper so both `CopySpectatorLinkButton` and the new QR component derive an identical URL from one call site — makes FR-002's "exact same URL" guarantee structural rather than a duplicated-literal convention that could silently drift.
3. Place the QR code inline in the Live Scoring screen's existing sticky header, next to the copy-link button, sized ~56×56px to fit the header's existing control-row conventions while staying reliably scannable at the close range the feature's own interaction pattern implies — rejected a reveal-on-tap/modal approach since that would violate FR-001's "no additional tap."
4. Test strategy: full unit coverage on the one piece of real logic (`buildSpectatorUrl`), a component test on the new QR wrapper (mocking `qrcode.react`, reusing the `vi.mock` pattern already established in `SpectatorPage.test.tsx`), and an extension of that same spectator test to assert no QR code ever renders there (FR-005) — no QR-decoding dependency introduced purely for testing, which would have been overkill.

Wrote `data-model.md` (explicitly: no schema changes, no new entities — just the shared URL helper and a purely presentational component) and `quickstart.md` (6 manual scenarios: no-extra-tap visibility, scan-to-correct-view, per-match distinctness, absence on the spectator view, correctness after match completion, no layout regression on narrow viewports). Filled `plan.md`'s Technical Context (frontend-only change, one new dependency) and ran the full Constitution Check — all 6 principles PASS; called out Principle IV explicitly (new dependency, not a stack deviation, but flagged deliberately per the principle's spirit rather than added silently). Ran `update-agent-context.ps1 -AgentType claude`, which updated `CLAUDE.md`.

## Outcome

- ✅ Impact: Design artifacts complete and ready for `/sp.tasks`.
- 🧪 Tests: none (plan stage) — test strategy specified for implementation (unit test for the URL helper, component test for the QR wrapper, spectator-view negative-assertion extension).
- 📁 Files: `specs/005-qr-spectator-link/{plan.md,research.md,data-model.md,quickstart.md}`, `CLAUDE.md` (auto-updated).
- 🔁 Next prompts: `/sp.tasks` to generate the task breakdown; this feature is small enough that both user stories (P1 display/scan, P2 per-match correctness) may collapse into very few tasks.
- 🧠 Reflection: Much smaller decision surface than 004 — the only genuinely architectural call is "add a new frontend dependency," which is common enough not to warrant a full ADR, but is still called out explicitly in the Constitution Check per Principle IV's spirit (deliberate, not incidental, additions).

## Evaluation notes (flywheel)

- Failure modes observed: none — `setup-plan.ps1` and `update-agent-context.ps1` both ran cleanly.
- Graders run and results (PASS/FAIL): Constitution Check — PASS on all 6 principles, documented inline in plan.md.
- Prompt variant (if applicable): n/a
- Next experiment (smallest change to try): none needed.
