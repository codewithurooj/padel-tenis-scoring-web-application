# Implementation Plan: QR Code for Spectator Link

**Branch**: `005-qr-spectator-link` | **Date**: 2026-07-08 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/005-qr-spectator-link/spec.md`

**Note**: This template is filled in by the `/sp.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

Add a scannable QR code to the Live Scoring screen's header, next to the existing "Copy spectator link" button, encoding the exact same spectator URL. Implemented entirely on the frontend: a new `buildSpectatorUrl(matchId)` helper is extracted from `CopySpectatorLinkButton` so both the button and the new QR component derive the identical URL from one call site (structurally guaranteeing FR-002), rendered via a new `qrcode.react` dependency as inline SVG — fully client-side, no network call, no new backend data or endpoints. The QR code is a pure function of `matchId` and the page's own origin; it requires no state, no data fetching, and never appears on the Spectator view.

## Technical Context

**Language/Version**: TypeScript 5.x / Next.js 14+ App Router (frontend, unchanged); no backend changes at all
**Primary Dependencies**: React/Tailwind (unchanged) + **one new dependency**: `qrcode.react` (client-side SVG QR rendering, no network dependency — research.md #1)
**Storage**: N/A — no database involvement whatsoever (spec.md FR-006)
**Testing**: Vitest (existing frontend suite) — new unit test for `buildSpectatorUrl`, new component test for the QR wrapper (mocking `qrcode.react`, following the existing `SpectatorPage.test.tsx` `vi.mock` pattern), and an extension of `SpectatorPage.test.tsx` to assert no QR code renders there (FR-005)
**Target Platform**: Web (mobile-first responsive), same as existing app
**Project Type**: Web application (frontend + backend) — this feature touches only `frontend/`
**Performance Goals**: No new performance budget — SVG QR generation is a synchronous, client-side, sub-millisecond operation at this data size (a short URL)
**Constraints**: Must not add any new backend endpoint, database change, or network call (FR-006/SC-004); must not require any additional tap to reveal (FR-001); must never render on the Spectator view (FR-005)
**Scale/Scope**: One new npm dependency, one new shared URL-builder helper, one new presentational component, one existing component (Live Scoring header) updated to render it — no new screens, no new routes

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **I. Test-First Development (NON-NEGOTIABLE)** — PASS. The one piece of real logic (`buildSpectatorUrl`) gets full unit coverage written first; the QR rendering itself is a thin, tested-upstream third-party component, not business logic requiring its own algorithmic test coverage.
- **II. Programmatic Score Integrity** — PASS (not applicable). This feature touches no score data, no mutation path, no backend at all.
- **III. Simplicity / No Over-Engineering (NON-NEGOTIABLE)** — PASS. Exactly one new dependency, chosen specifically because it's the smallest option that fully satisfies the requirement (research.md #1 rejects both a hand-rolled encoder and a heavier general-purpose alternative). No speculative QR functionality beyond spectator-link sharing (FR-008 explicitly excludes join-as-player/login QR uses).
- **IV. Approved Technology Stack** — PASS with a minor, deliberate addition: `qrcode.react` is a new frontend dependency, not a stack deviation (still React/Next.js/TypeScript) — flagged explicitly here rather than silently added, since Principle IV asks that additions be deliberate even when they don't rise to the level of an ADR-worthy stack deviation.
- **V. Mobile-First, Zero-Friction UX** — PASS. Adds zero taps (FR-001); placed inline in the existing header control row rather than behind a reveal interaction (research.md #3); does not push the scoring controls off-screen or require extra scrolling (edge case in spec.md).
- **VI. Integration & Contract Testing** — PASS (not applicable). No API contract changes exist for this feature — see data-model.md ("Schema changes: None").

No violations requiring Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/005-qr-spectator-link/
├── plan.md              # This file (/sp.plan command output)
├── research.md          # Phase 0 output (/sp.plan command)
├── data-model.md        # Phase 1 output (/sp.plan command) — no schema/contract changes
├── quickstart.md        # Phase 1 output (/sp.plan command)
├── checklists/
│   └── requirements.md
└── tasks.md              # Phase 2 output (/sp.tasks command - NOT created by /sp.plan)
```

No `contracts/` directory — this feature makes no API contract changes (data-model.md).

### Source Code (repository root)

Existing web application structure (Option 2), reused as-is — this feature touches only `frontend/`, no backend files at all:

```text
frontend/
├── package.json                              # MODIFIED — add `qrcode.react` dependency
├── src/
│   ├── lib/
│   │   └── spectator-url.ts                  # NEW — buildSpectatorUrl(matchId)
│   ├── components/
│   │   ├── CopySpectatorLinkButton.tsx       # MODIFIED — use the shared buildSpectatorUrl
│   │   └── SpectatorQrCode.tsx               # NEW — renders <QRCodeSVG value={...} />
│   └── app/matches/[matchId]/
│       └── page.tsx                          # MODIFIED — render <SpectatorQrCode> in the header
└── tests/unit/
    ├── spectator-url.test.ts                 # NEW
    ├── SpectatorQrCode.test.tsx               # NEW
    └── SpectatorPage.test.tsx                 # MODIFIED — assert no QR code renders (FR-005)
```

**Structure Decision**: Reuses the existing `frontend/` Next.js structure unchanged — no new backend involvement, no new routes, no new top-level directories. The only structural additions are one shared URL helper and one small presentational component, following the same "small, single-purpose component taking only `matchId`" pattern already established by `CopySpectatorLinkButton`.

## Complexity Tracking

*No Constitution Check violations — table not needed.*
