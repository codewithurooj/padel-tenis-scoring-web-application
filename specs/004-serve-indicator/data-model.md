# Phase 1 Data Model: Serve Indicator

## Schema change

### `Player` table — add `slot` column

```
Player
├── id: UUID (pk, unchanged)
├── team_id: UUID (fk, unchanged)
├── player_name: str (unchanged)
└── slot: int  ← NEW. 0 or 1. 0 = that team's "Player 1" for serve-rotation
                purposes, 1 = "Player 2". Assigned once at match creation from
                the submitted team_a_players/team_b_players index; immutable
                for the lifetime of the match (no roster editing exists).
```

- **Migration**: one Alembic migration adding `slot INTEGER NOT NULL` to `player`, following the existing single-migration precedent (`backend/alembic/versions/005f55cc812a_create_match_management_tables.py`). No backfill concern for existing rows in dev/staging since this is pre-launch; if any rows exist, backfill `slot` by `ROW_NUMBER() OVER (PARTITION BY team_id ORDER BY id) - 1` as a best-effort default (order is already best-effort today).
- **Write path**: `match_service.create_match` sets `slot=i` when inserting each `Player` from `enumerate(team_a_players)` / `enumerate(team_b_players)`.
- **Read path**: `match_service.serialize_match_detail`'s two `select(Player).where(Player.team_id == ...)` queries add `.order_by(Player.slot)`.

No other tables change. No new tables (per spec scope note).

## Derived (non-persisted) concepts

### `ServerSlot` (scoring_engine, new)

```python
@dataclass(frozen=True)
class ServerSlot:
    team: Team          # Team.A | Team.B
    player_index: int   # 0 (singles, or doubles "Player 1") | 1 (doubles "Player 2" only)
```

Produced by `scoring_engine.serve.derive_current_server(events, is_doubles) -> Optional[ServerSlot]`. Not persisted — recomputed from the `ScoreEvent` log on every read, exactly like `SetScore` from `set_history.py`. Returns `None` only when `events` is empty in a way that leaves no defined server (not expected in practice — game 1 point 0 is always well-defined as slot 0; documented for type-completeness, matching `Optional[Team] winner` on `ScoreState`).

### API response addition

`ScoreStateSchema` (backend `api/schemas.py`) and `ScoreState` (frontend `api-client.ts`) both gain:

```
server: ServerSchema | null
```

```python
class ServerSchema(BaseModel):
    team: TeamSide          # "A" | "B"
    player_name: str        # resolved server-side from Player.player_name via slot
```

Resolution happens in `serialize_match_detail`: call `derive_current_server(events, is_doubles)`, then look up `player_name` from the already-loaded `players_a`/`players_b` lists by `player_index`. `events` here is the same `ScoreEvent` row set already fetched for `set_scores` today — currently that fetch is gated to `match.status == COMPLETED` only (used for the final breakdown); it must be loosened to run for ongoing matches too, since server must be live during play, not just after completion.

## State transitions

No new state machine — `derive_current_server` is a pure read over the existing point/game/set/tie-break state transitions already implemented and tested in `engine.py`. It adds no new transitions and cannot itself mutate state (satisfies FR-004: no manual override surface).

## Validation rules

- `slot` MUST be `0` for a team's only player (singles) or first player (doubles), and `1` only for a doubles team's second player — enforced by construction (`enumerate()` at creation time), not a DB constraint (consistent with how the "exactly 2 players per team" rule is enforced at the service layer today per `player.py`'s existing docstring).
