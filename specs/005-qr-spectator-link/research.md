# Phase 0 Research: QR Code for Spectator Link

## 1. How is the QR code generated?

**Decision**: Add `qrcode.react` (a small, framework-native React component library that renders a QR code as inline SVG, entirely client-side, using the well-established `qrcode`/QR-encoding algorithm under the hood) as a new frontend dependency. Render it as `<QRCodeSVG value={spectatorUrl} />` inside a new client component.

**Rationale**:
- Confirmed via `frontend/package.json` that the project currently has zero QR-related dependencies (`next`, `react`, `react-dom` are the only runtime deps) — this is a genuinely new capability, not a reuse of something already present.
- Client-side SVG generation has no network dependency, satisfying FR-006 ("no new backend data or endpoints") and SC-004 ("zero new network requests") by construction, and the "works offline" edge case in spec.md — an `<img src="https://api.qrserver.com/...">`-style third-party image API was considered and rejected specifically because it would silently introduce a network dependency and an external data leak (the spectator URL, including the match id, would be sent to a third party) for something that can be done entirely locally.
- SVG output (vs. Canvas) scales crisply at any display size without pixelation, which matters since edge cases call out small-phone-screen legibility, and SVG is trivially stylable with the existing Tailwind dark theme (matching foreground/background colors to the existing `ink`/`chalk` palette used elsewhere in `LiveScoreboard.tsx`).
- `qrcode.react` is a thin, single-purpose, actively-maintained wrapper with no further transitive runtime dependencies of consequence — consistent with Constitution Principle III (no over-engineering): it is the smallest addition that fully satisfies the requirement, not a general-purpose "QR/barcode toolkit."

**Alternatives considered**:
- *Hand-rolled QR encoder*: rejected — QR encoding (Reed–Solomon error correction, version/mask selection) is a well-defined but nontrivial algorithm; reimplementing it would violate Constitution Principle III far more than adding one small, focused dependency.
- *Third-party QR image API (e.g., `api.qrserver.com`)*: rejected — introduces a network dependency and leaks match URLs to a third party, directly contradicting FR-006/SC-004 and the "must render offline" edge case.
- *`qrcode` (the underlying core library) used directly with manual canvas/SVG wiring*: rejected in favor of `qrcode.react`, which already wraps the same encoding logic in a ready-made, tested React component — using it directly would just be re-implementing what the React wrapper already provides, for no benefit.

## 2. Where does the spectator URL come from?

**Decision**: Extract the existing inline URL construction in `CopySpectatorLinkButton.tsx` (`` `${window.location.origin}/matches/${matchId}/watch` ``) into a small shared helper, `buildSpectatorUrl(matchId: string): string`, in `frontend/src/lib/`. Both `CopySpectatorLinkButton` and the new QR component call this same helper.

**Rationale**: FR-002 requires the QR code to encode "the exact same spectator URL" as the copy-link button. Extracting one shared function makes that guarantee structural (both call sites are provably identical) rather than a convention that could silently drift if someone edits one call site and not the other — directly satisfies FR-002 and US2 (per-match correctness) with no duplicated logic, per Constitution Principle III.

**Alternatives considered**: Leaving the URL construction duplicated in two components — rejected, since a future edit to one and not the other would violate FR-002 without any test catching it structurally (a duplicated-string test can still pass while the values silently diverge if only one literal is updated).

## 3. Where does the QR code render in the UI?

**Decision**: Render the QR code inline in the Live Scoring screen's existing sticky header, directly beside the existing `CopySpectatorLinkButton`, sized to fit the header's existing control row (roughly 56×56px — large enough to be reliably camera-scannable at the close range implied by the feature's own interaction pattern: "organizer shows their phone screen, spectator's phone scans it," typically a few inches to a foot away — while staying inside the header's existing `min-h-[44px]` control-row sizing convention already used by every other header control).

**Rationale**: FR-001 requires zero extra taps to reveal it, and FR-003 requires it be positioned near the copy-link control — both are satisfied by placing it inline in the same header row rather than behind a reveal/expand interaction (e.g., a "Show QR" button opening a modal), which was considered and rejected because it would require an extra tap, violating FR-001 outright. The existing header (`matches/[matchId]/page.tsx`) already lays out back-button, match name, a control button, and a status pill in one flex row — adding one more fixed-size item to that row is consistent with the screen's current structure and requires no layout redesign, satisfying Constitution Principle V (mobile-first, no screen requiring more than 2 taps — this adds zero taps) and the edge case about not pushing scoring controls off-screen (the header is a separate sticky region from the scoring controls at the bottom of the screen).

**Alternatives considered**:
- *Modal/expand-on-tap reveal*: rejected — directly violates FR-001's "no additional tap required."
- *Placing it in the main content area below the scoreboard*: rejected — further from the copy-link control (violates the spirit of FR-003's "next to/near"), and risks pushing the scoring controls further down on short screens, worsening the edge case about not requiring extra scrolling.

## 4. Testing approach

**Decision**: Unit-test `buildSpectatorUrl` directly (pure function, trivial to test exhaustively). Component-test the new QR component to confirm it receives the correctly-constructed `value` prop (via mocking `qrcode.react`, following the existing `vi.mock` pattern already used in `SpectatorPage.test.tsx`). Extend the existing `SpectatorPage.test.tsx` "no mutating controls" test to also assert no QR code renders on the spectator route (FR-005).

**Rationale**: Constitution Principle I mandates tests-first for "business logic" — `buildSpectatorUrl` is the one piece of actual logic here (everything else is a third-party-rendered display), so it gets full unit coverage. The component-level tests then verify the two structural guarantees the spec cares about (correct URL in, and never rendered on the spectator view) without needing to actually decode rendered QR pixels in a unit test, which would require a QR-decoding dependency purely for test purposes — rejected as overkill for verifying a value that's already provably correct at the prop level.
