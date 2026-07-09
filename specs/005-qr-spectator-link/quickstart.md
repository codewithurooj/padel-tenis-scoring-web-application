# Quickstart: Verifying the QR Code for Spectator Link

Manual verification steps once implementation is complete. Assumes the backend and frontend dev servers are both running locally.

## 1. QR code is visible with no extra tap

1. Create a new match and open its Live Scoring screen.
2. **Expect**: a QR code is visible in the header immediately, right next to the "Copy spectator link" control — no button to tap, no menu to open.

## 2. Scanning opens the correct spectator view

1. On a phone, open the camera app and point it at the QR code shown on the Live Scoring screen (on a second device/monitor).
2. **Expect**: the camera recognizes the code and offers to open a link; tapping it opens the spectator view (`/matches/{id}/watch`) for that exact match, showing the live score, with no login prompt.
3. Compare against tapping "Copy spectator link" and pasting the URL elsewhere — **expect** both URLs are byte-identical.

## 3. Per-match correctness

1. Create two different matches in two browser tabs.
2. Open each one's Live Scoring screen and note their QR codes look visibly different.
3. Scan each — **expect** each opens only its own match, never the other one's.

## 4. Not present on the Spectator view

1. Open the Spectator view for a match (via the copied link or QR scan).
2. **Expect**: no QR code appears anywhere on this read-only screen.

## 5. Completed match still shares correctly

1. Finish a match (reach the win condition, end it).
2. Return to (or stay on) its Live Scoring screen.
3. **Expect**: the QR code is still visible and still scans to the correct (now-completed) match's spectator view.

## 6. No layout regression

1. On a narrow phone-width viewport, confirm the header (back button, match name, QR code, copy-link button, status pill) doesn't overflow awkwardly, and the scoring controls at the bottom of the screen remain reachable without extra scrolling.
