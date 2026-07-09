# Phase 1 Data Model: QR Code for Spectator Link

## Schema changes

None. This feature introduces no new database tables, columns, or migrations (per spec.md FR-006 and the feature's scope note). No backend files are touched at all.

## Derived (non-persisted) concepts

### Spectator URL (already exists — being made structurally shared, not newly introduced)

```
buildSpectatorUrl(matchId: string): string
  => `${window.location.origin}/matches/${matchId}/watch`
```

Already computed today inline in `CopySpectatorLinkButton.tsx`. This feature extracts it to `frontend/src/lib/spectator-url.ts` so both the copy-link button and the new QR component derive it from one call site (research.md #2), then consumes it as the `value` passed into the QR rendering component. Not persisted anywhere — computed fresh on each render from the `matchId` already present in the page's route params.

### QR code rendering (new, purely presentational)

A new client component, `SpectatorQrCode` (`frontend/src/components/SpectatorQrCode.tsx`), taking one prop:

```typescript
{ matchId: string }
```

Internally calls `buildSpectatorUrl(matchId)` and renders `<QRCodeSVG value={spectatorUrl} .../>` from `qrcode.react`. No state, no side effects, no data fetching — a pure presentational wrapper, matching the pattern already used by `CopySpectatorLinkButton` (a small, single-purpose component taking only `matchId`).

## State transitions

None. There is no state machine here — the QR code is a pure function of `matchId` (which never changes for a given page) and `window.location.origin` (fixed per deployment). It never needs to be recomputed in response to match state changes (score updates, pause/resume, completion) — it renders once and stays correct for the lifetime of the page, since the spectator route itself already handles all those match-state variations.

## Validation rules

None beyond what already exists — `matchId` is already a validated route param by the time either `CopySpectatorLinkButton` or `SpectatorQrCode` receives it (the page already 404s via `getMatch` before rendering its header if the match doesn't exist).
