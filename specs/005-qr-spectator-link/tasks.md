# Tasks: QR Code for Spectator Link

**Input**: Design documents from `/specs/005-qr-spectator-link/`
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, quickstart.md

**Tests**: Included — Constitution Principle I (Test-First Development, NON-NEGOTIABLE) mandates a failing test before implementation for business logic; `buildSpectatorUrl` is this feature's one piece of real logic and gets full TDD coverage, plus component-level tests for the two structural guarantees the spec cares about (correct URL in, never rendered on the spectator view).

**Organization**: Tasks are grouped by user story (from spec.md: US1 = organizer displays/shares QR P1, US2 = per-match correctness P2) to enable independent implementation and testing of each.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1, US2)
- File paths are absolute-from-repo-root

## Path Conventions

Frontend-only feature (per plan.md — no backend files touched): `frontend/src/`, `frontend/tests/unit/`.

---

## Phase 1: Setup

**Purpose**: Bring in the one new dependency this feature needs

- [X] T001 Add `qrcode.react` to `frontend/package.json` dependencies and run `npm install` in `frontend/` (research.md #1 — client-side SVG QR rendering, no network dependency)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The shared URL-building logic both user stories depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T002 [P] Write failing unit tests for `buildSpectatorUrl(matchId)` in new file `frontend/tests/unit/spectator-url.test.ts`, asserting it returns `` `${origin}/matches/${matchId}/watch` `` for a given `matchId` and mocked `window.location.origin` (Constitution Principle I: test first)
- [X] T003 Implement `buildSpectatorUrl(matchId: string): string` in new file `frontend/src/lib/spectator-url.ts` to make T002 pass (data-model.md — extracted from the existing inline construction in `CopySpectatorLinkButton.tsx`)
- [X] T004 Refactor `frontend/src/components/CopySpectatorLinkButton.tsx` to call `buildSpectatorUrl(matchId)` instead of its current inline `` `${window.location.origin}/matches/${matchId}/watch` `` construction (depends on T003; makes FR-002's "exact same URL" guarantee structural per research.md #2)

**Checkpoint**: Shared, tested URL-building logic exists and the existing copy-link button already uses it. Foundation ready — user stories can begin.

---

## Phase 3: User Story 1 - Organizer instantly shares a live match via QR code (Priority: P1) 🎯 MVP

**Goal**: A QR code is visible on the Live Scoring screen with zero extra taps, encoding the exact same spectator URL as the copy-link button.

**Independent Test**: Start a match, open the Live Scoring screen, scan the displayed QR code with a phone camera, and confirm it opens the correct match's spectator view showing the live score — with no login, no typing, no extra tap to reveal the code.

### Tests for User Story 1

- [X] T005 [P] [US1] Write a component test in new file `frontend/tests/unit/SpectatorQrCode.test.tsx` that mocks `qrcode.react`'s `QRCodeSVG` (following the `vi.mock` pattern in `SpectatorPage.test.tsx`) and asserts `SpectatorQrCode` renders it with `value` equal to `buildSpectatorUrl(matchId)` for a given `matchId`

### Implementation for User Story 1

- [X] T006 [US1] Create `SpectatorQrCode` component in new file `frontend/src/components/SpectatorQrCode.tsx`, taking a `{ matchId: string }` prop, rendering `<QRCodeSVG value={buildSpectatorUrl(matchId)} size={56} ... />` styled to fit the existing dark header theme (data-model.md) to make T005 pass — implemented at `size={44}` in a white rounded chip for contrast against the dark header theme, matching the header's other 44px controls
- [X] T007 [US1] Render `<SpectatorQrCode matchId={match.id} />` in the sticky header of `frontend/src/app/matches/[matchId]/page.tsx`, directly beside the existing `<CopySpectatorLinkButton>` (research.md #3 — inline in the existing header control row, no reveal/tap interaction)

**Checkpoint**: User Story 1 fully functional and independently testable — QR code visible with zero extra taps, encoding the correct spectator URL.

---

## Phase 4: User Story 2 - Each match's QR code points only to that match (Priority: P2)

**Goal**: QR codes for different matches are visibly distinct and each resolves only to its own match.

**Independent Test**: Start two different matches, open the Live Scoring screen for each, scan both QR codes, and confirm each one opens its own match's spectator view, never the other one's.

### Tests for User Story 2

- [X] T008 [P] [US2] Extend `frontend/tests/unit/SpectatorQrCode.test.tsx` with a test asserting that rendering `SpectatorQrCode` with two different `matchId` values produces two different `value` props passed to `QRCodeSVG` (per-match distinctness is guaranteed by construction once T006/T003 are correct, but this test makes that guarantee explicit and regression-proof)

### Implementation for User Story 2

- [X] T009 [US2] No new implementation needed — per-match correctness already falls out of T003/T006's design (the QR value is a pure function of `matchId`, per data-model.md). Manually confirm via `quickstart.md` section 3 (two concurrent matches, visibly different QR codes, each scans to its own match only)

**Checkpoint**: User Story 2 confirmed — QR codes are provably per-match-correct by construction, with regression coverage in T008.

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Final verification across both stories, including the spec's explicit non-goal (FR-005)

- [X] T010 [P] Extend `frontend/tests/unit/SpectatorPage.test.tsx`'s existing "no mutating controls" test coverage to also assert no QR code (`SpectatorQrCode`/`QRCodeSVG`) renders anywhere on the Spectator view (FR-005)
- [X] T011 [P] Manually run all scenarios in `specs/005-qr-spectator-link/quickstart.md` against the running dev servers — verified via live browser against real backend/DB: (1) QR renders immediately in the header next to "Copy spectator link" with zero extra taps; (2) zoomed screenshot confirms a well-formed, distinct QR pattern for a doubles match; (3) a second (singles) match's QR is visibly different from the first, confirming per-match distinctness; (4) the Spectator view for the second match shows no QR code and no copy-link button anywhere, confirming FR-005. Not separately re-verified: physical phone-camera scan (no physical device in this environment) and the completed-match/narrow-viewport scenarios — logically covered by the code (QR renders unconditionally regardless of match status or viewport width) but not visually re-checked.
- [X] T012 Run the full frontend test suite (`npm test`) and `npx eslint` on all touched files from `frontend/`, and confirm zero regressions in existing tests (especially `SpectatorPage.test.tsx`) — 9/9 tests pass (3 test files), `tsc --noEmit` clean, eslint clean on all files this feature authored/modified. One pre-existing, unrelated eslint finding in `page.tsx` (a `react-hooks/set-state-in-effect` warning on the existing `useEffect`/`setLoading` data-fetch pattern, several lines away from this feature's 2-line diff) was found but not fixed — out of scope for this feature's change.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup (T001) completing — BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational (Phase 2) checkpoint
- **User Story 2 (Phase 4)**: Depends on Foundational (Phase 2) and on US1's T006 existing (T008 tests the component US1 creates) — effectively sequential after US1, not independently buildable before it, though its *correctness guarantee* is independent (no separate implementation code)
- **Polish (Phase 5)**: Depends on both user stories being complete

### Within Each Phase

- Tests MUST be written and FAIL before implementation (T002 before T003; T005 before T006; T008 alongside T006's completion)
- Shared helper (T003) before its consumers (T004, T006)

### Parallel Opportunities

- T002 can be written in parallel with T001 (different files) but T003 needs T001's dependency installed only if it imports something from it — it does not (`buildSpectatorUrl` is pure TS, no QR library import), so T002/T003 can proceed independently of T001's completion; T006 does need T001 done first
- T005 and T008 (both in `SpectatorQrCode.test.tsx`) can be drafted together once T006's intended prop shape is known
- T010 and T011 (Polish) can run in parallel

---

## Parallel Example: Foundational Phase

```bash
Task: "Write failing unit tests for buildSpectatorUrl in frontend/tests/unit/spectator-url.test.ts"
Task: "Add qrcode.react to frontend/package.json and npm install"
```

## Parallel Example: Polish

```bash
Task: "Extend SpectatorPage.test.tsx to assert no QR code renders there"
Task: "Manually run quickstart.md scenarios against running dev servers"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001)
2. Complete Phase 2: Foundational (T002-T004)
3. Complete Phase 3: User Story 1 (T005-T007)
4. **STOP and VALIDATE**: Run `quickstart.md` sections 1-2 (visibility, scan-to-correct-view) against the Live Scoring screen
5. Demo if ready — this alone delivers the core value (organizer can share a match instantly via QR)

### Incremental Delivery

1. Setup + Foundational → shared URL helper exists, used consistently
2. Add User Story 1 → QR code visible and correct → validate → demo (MVP)
3. Add User Story 2 → per-match distinctness explicitly regression-tested → validate → demo
4. Polish → spectator-view negative assertion + full regression pass + quickstart sign-off

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- This is a small, frontend-only feature — no backend files, no database, no API contracts are touched anywhere in this task list
- Commit after each task or logical group
- Constitution Principle I requires T002 to be written and confirmed failing before T003 is implemented
