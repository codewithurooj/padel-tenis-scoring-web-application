# Feature Specification: QR Code for Spectator Link

**Feature Branch**: `005-qr-spectator-link`
**Created**: 2026-07-08
**Status**: Draft
**Input**: User description: "Feature: QR Code for Spectator Link — Add a QR code to the Live Scoring screen that a phone camera can scan to instantly open that match's spectator link — as an addition alongside the existing 'Copy spectator link' button, not a replacement for it. The QR code encodes the exact same spectator URL that the existing copy-link button already produces. The QR code is visible directly on the Live Scoring screen, next to/near the copy-link button — no extra click needed to reveal it. Scanning requires no login/account. Organizer-facing convenience only — does not appear on the Spectator view, and creates no new backend data or endpoints. Out of scope: no QR codes for anything else (no join-as-player QR, no QR-based login)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organizer instantly shares a live match via QR code (Priority: P1)

An organizer running live scoring wants to get spectators watching quickly — instead of reading a link aloud or typing it into a message, they show their phone screen and let a spectator scan a QR code with their own phone camera to land directly on the live match.

**Why this priority**: This is the entire value of the feature. Without it, there is nothing to build — it is the core (and only) capability requested.

**Independent Test**: Start a match, open the Live Scoring screen, scan the displayed QR code with a phone camera, and confirm it opens the correct match's spectator view showing the live score — with no login, no typing, and no extra tap to reveal the code.

**Acceptance Scenarios**:

1. **Given** an organizer has opened the Live Scoring screen for a match, **When** the screen finishes loading, **Then** a QR code is visible on screen next to the existing "Copy spectator link" control, with no additional tap required to reveal it.
2. **Given** the QR code shown on the Live Scoring screen, **When** a spectator scans it with a phone camera app, **Then** their device opens the same read-only spectator view for that exact match that the "Copy spectator link" button's URL would open.
3. **Given** a spectator has scanned the QR code, **When** the spectator view loads, **Then** no login, account creation, or additional credential entry is required — consistent with today's spectator link behavior.
4. **Given** the Live Scoring screen for a match, **When** the organizer looks at the Spectator view for that same match (e.g., via the existing link), **Then** no QR code appears there — the QR code is only ever shown on the organizer's Live Scoring screen.

---

### User Story 2 - Each match's QR code points only to that match (Priority: P2)

An organizer running multiple matches back-to-back (or with several devices scoring different courts at once) needs to be confident that the QR code shown for one match never accidentally sends a spectator to a different match.

**Why this priority**: Correctness safety net once the core display works — a QR code that occasionally resolves to the wrong match would be worse than no QR code, actively misdirecting spectators.

**Independent Test**: Start two different matches, open the Live Scoring screen for each, scan both QR codes, and confirm each one opens its own match's spectator view, never the other one's.

**Acceptance Scenarios**:

1. **Given** two separate ongoing matches, **When** their respective Live Scoring screens are opened, **Then** each displays a visibly distinct QR code.
2. **Given** the QR code for Match A, **When** it is scanned, **Then** it opens Match A's spectator view only, never Match B's.

---

### Edge Cases

- What happens if the match has already ended (status COMPLETED)? The QR code still resolves to that match's spectator view, consistent with the existing spectator link, which already supports viewing completed matches' final scores.
- What happens on a very small phone screen where space is tight? The QR code must remain large and clear enough to be reliably camera-scannable per standard QR sizing/contrast conventions, without pushing the existing scoring controls off-screen or requiring extra scrolling to reach them (Constitution Principle V: no screen may require more than 2 taps to record a point).
- What if the organizer's device has no network connection at the moment the Live Scoring screen loads? The QR code must still render, since it only encodes a URL string already known to the client (match id + origin) — it does not depend on a network call to generate.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The Live Scoring screen MUST display a QR code for every match, visible immediately on screen load with no additional tap or click required to reveal it.
- **FR-002**: The QR code MUST encode the exact same spectator URL that the existing "Copy spectator link" control produces for that same match.
- **FR-003**: The QR code MUST be positioned directly next to or near the existing "Copy spectator link" control on the Live Scoring screen.
- **FR-004**: Scanning the QR code and reaching the spectator view MUST require no login, account, or credential of any kind, consistent with the existing spectator link.
- **FR-005**: The QR code MUST NOT appear anywhere on the Spectator view — it is exclusively an organizer-facing sharing convenience on the Live Scoring screen.
- **FR-006**: This feature MUST NOT introduce any new backend data storage or API endpoints — the QR code is derived entirely from the match's existing spectator URL, which already exists today.
- **FR-007**: Each match's QR code MUST be distinct from every other match's QR code and MUST resolve only to that specific match's spectator view.
- **FR-008**: The feature MUST NOT provide QR-code functionality for any purpose other than read-only spectator-match sharing (explicitly out of scope: a "join as player" QR code, any QR-based login/authentication flow).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A spectator can go from "camera pointed at the organizer's screen" to "watching the live score" in under 5 seconds, with zero manual typing and zero account setup.
- **SC-002**: 100% of scanned QR codes across any set of concurrently active matches resolve to their own correct match's spectator view — verified with at least two matches running at once.
- **SC-003**: The QR code is visible on the Live Scoring screen in 100% of page loads with zero additional taps needed to reveal it.
- **SC-004**: This feature adds zero new network requests to any backend service — the QR code and the link it encodes are both produced entirely from data the client already has when the Live Scoring screen loads.

## Assumptions

- The QR code is generated entirely on the organizer's device (client-side), from the same match id and origin URL the existing "Copy spectator link" button already uses — not via a call to an external QR-generation service — so it introduces no new network dependency and satisfies FR-006's "no new backend" constraint by construction.
- No specific QR code pixel size or visual style was specified; a standard, reliably camera-scannable size and sufficient contrast against the existing dark scoring-screen theme is assumed, consistent with the product's existing mobile-first visual style (Constitution Principle V).
- The QR code encodes the same URL structure the copy-link button already uses (an absolute URL built from the current origin and the match's spectator route) rather than a new shortened or obfuscated link scheme.
