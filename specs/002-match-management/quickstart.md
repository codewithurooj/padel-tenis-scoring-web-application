# Quickstart: Match Management

**Feature**: 002-match-management | **Date**: 2026-07-02

This walks through validating the feature end-to-end once implemented — it doubles as the
manual smoke test and the backbone for the Playwright e2e test from research.md #7.

## Prerequisites

- Backend: Python 3.11, `backend/` deps installed (`pip install -e .[dev]` or equivalent),
  local Postgres running (`docker compose up -d postgres` — research.md #4).
- Frontend: Node.js 20+, `frontend/` deps installed (`npm install`).
- Backend `.env` (not committed) with `DATABASE_URL` pointing at local Postgres for dev, and
  a separate test database URL for the integration test suite.

## 1. Run migrations

```bash
cd backend
alembic upgrade head
```

## 2. Start the backend

```bash
cd backend
uvicorn src.api.main:app --reload
```

## 3. Start the frontend

```bash
cd frontend
npm run dev
```

## 4. Walk the golden path

1. Open the Home screen (`/`) — no matches yet, both lists empty.
2. Click "Create New Match": enter Team A name, Team B name, 2 players each, choose
   "Best of 3 sets", tie-break enabled. Submit.
   - **Expect**: redirected to `/matches/{id}`, showing Love-Love, Games 0-0, Sets 0-0.
3. Tap "Point Team A" four times in a row.
   - **Expect**: 15 → 30 → 40 → Game (games_a becomes 1, points reset to Love-Love).
4. Drive the score to 40-40 (e.g. alternate points until both reach 3).
   - **Expect**: display shows "Deuce"; next point to either team shows "Advantage A" or
     "Advantage B"; the following point either returns to Deuce or wins the game.
5. Reload the page (`F5` / hard refresh) at any point mid-game.
   - **Expect**: identical score shown after reload — no reset (FR-007).
6. Tap "Undo last point".
   - **Expect**: score reverts to exactly the state before the last tap.
7. Drive one team to 6 games each to trigger a tie-break (tie-break enabled).
   - **Expect**: score display switches to plain numeric points (e.g. "3" not "40"); reload
     mid-tie-break and confirm numeric display is restored, not Love/15/30/40 (FR-007).
8. Tap "Pause match".
   - **Expect**: "Match Paused" banner appears; point/undo buttons disabled; Home screen's
     Ongoing list shows this match labeled "Paused".
9. Tap "Resume".
   - **Expect**: banner disappears, buttons re-enable, score unchanged from step 8.
10. Drive the match to a full win (2 sets for Best of 3).
    - **Expect**: "End match" control becomes enabled only once the win condition is met.
11. Tap "End match".
    - **Expect**: status becomes "completed"; all scoring controls disabled; match now
      appears only in the Home screen's Past Matches list.

## 5. Edge cases to spot-check

- Submit the create-match form with a blank player name → expect a clear validation error,
  no partial Match/Team/Player rows persisted (check DB directly or via `GET /matches`).
- With browser dev tools, resend the same `POST /matches/{id}/points` request body (same
  `client_request_id`) twice → expect the score to advance only once (FR-012).
- Attempt `POST /matches/{id}/points` against a match already `COMPLETED` → expect `409`.
- Open the same match in two tabs, pause it in tab 1, then tap "Point Team A" in tab 2
  (without reloading tab 2 first) → expect `409`, not a silently-applied point (FR-006).

## 6. Automated verification

```bash
# Backend: unit + contract + integration (real local Postgres)
cd backend
pytest

# Frontend: component/unit tests
cd frontend
npm run test

# End-to-end (starts both servers against the test DB, or point at already-running dev servers)
cd frontend
npm run test:e2e
```

All of the above must pass, per SC-003 (integration tests exercise real persistence, not
mocks) and Constitution Principle VI.
