# Quickstart: Scoring Engine

**Feature**: 001-scoring-engine | **Date**: 2026-07-02

This validates the engine end-to-end as a plain Python library — no server, DB, or UI
needed (SC-003). Intended as the smoke test a developer (or `002-match-management`) runs
first to confirm the module works before writing/consuming detailed unit tests.

## Setup

```bash
cd backend
py -m venv .venv
. .venv/Scripts/activate   # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install pytest
```

> **Note (Windows)**: use the `py` launcher, not bare `python` — on this machine (and
> commonly on Windows), `python`/`pytest` on PATH resolve to the Windows Store's
> app-execution-alias stub instead of a real interpreter. `py` (Python 3.12.10 here)
> is the reliable entry point. Once the venv above is activated, `python`/`pytest`
> inside it work normally since the venv's own Scripts directory takes priority.

## Run the unit test suite

```bash
cd backend
py -m pytest tests/unit/test_scoring_engine.py -v
```

All cases from `data-model.md` and the spec's Acceptance Scenarios (US1–US5) should pass.

## Manual smoke test (Python REPL)

```python
from src.scoring_engine import ScoringEngine, MatchConfig, MatchType, Team

# Best-of-3, tie-break enabled
config = MatchConfig(match_type=MatchType.BEST_OF_3, tie_break_enabled=True)
engine = ScoringEngine(config)

engine.award_point(Team.A)
print(engine.state)   # points_a=15 equivalent, points_b=Love

# Drive to deuce (Team A already has 1 point from above, so 2 more reaches 40)
for _ in range(2):
    engine.award_point(Team.A)
for _ in range(3):
    engine.award_point(Team.B)
print(engine.state)   # Deuce (40-40)

engine.award_point(Team.A)
print(engine.state)   # Advantage A

engine.undo()
print(engine.state)   # back to Deuce (40-40)

# ... drive to match completion, then confirm lockout:
# engine.award_point(Team.A) on a COMPLETED match returns the unchanged state.
```

## Acceptance checklist (traces to spec.md)

- [X] US1: Love→15→30→40, Deuce/Advantage loop, game win (spec US1 AC1–AC6)
- [X] US2: Set win at 6-4, continued play at 6-5→6-6, tie-break trigger/skip at 6-6
      depending on `tie_break_enabled` (spec US2 AC1–AC4)
- [X] US3: Numeric tie-break points, win-by-2 at 7-5 and 8-8→10-8, next set resets to
      normal scoring (spec US3 AC1–AC5)
- [X] US4: Best-of-1 and best-of-3 match completion; point-award rejected after
      `status == COMPLETED` (spec US4 AC1–AC3)
- [X] US5: Undo reverts exactly one event including across game/set/tie-break
      boundaries; empty-log undo is a no-op; 20 consecutive undos hold up (spec US5
      AC1–AC5, SC-004)

Verified via `backend/tests/unit/test_scoring_engine.py` (28/28 passing) and a manual
REPL smoke test on 2026-07-02 exercising deuce/advantage/undo and match-completion
lockout end-to-end.
