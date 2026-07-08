# Phase 0 Research: Serve Indicator

## 1. Where does server derivation live?

**Decision**: A new pure, stdlib-only module `backend/src/scoring_engine/serve.py`, following the exact precedent of `backend/src/scoring_engine/set_history.py`. It exposes one function:

```python
def derive_current_server(events: list[ScoreEvent], is_doubles: bool) -> Optional[ServerSlot]
```

`ServerSlot` is a small frozen dataclass/enum identifying `(team: Team, player_index: int)` — `player_index` is always `0` for singles, `0` or `1` for doubles.

**Rationale**:
- `engine.py` and `models.py` are explicitly called out as unmodified in prior features (comment at the top of `set_history.py`); the same "purely additive" pattern keeps the scoring engine's tested core untouched and avoids re-certifying `test_scoring_engine.py`.
- The function takes the **event log**, not just the current `ScoreState`, because the current state alone (`games_a`, `games_b`, `sets_a`, `sets_b`) does not retain how many total games were played in *already-completed* sets (games reset to 0-0 on every set win). Cumulative games-played-so-far is required to know whose turn it is, and — exactly like `derive_set_scores` — it can only be reconstructed by walking the log and detecting game-ending transitions (`games_a`/`games_b`/`sets_a`/`sets_b` increasing between consecutive events).
- Undo correctness (FR-005) falls out for free: the API/service layer already truncates the event log on undo (`ScoringEngine.undo()`); calling `derive_current_server` on the shortened log after undo gives the correct prior server with no server-specific undo logic needed. This mirrors how `derive_set_scores` already gets undo-correctness for free.

**Alternatives considered**:
- *Add a `games_completed` counter field to `ScoreState`/`engine.py`*: rejected — touches the tested core engine (Constitution Principle I says the engine has exhaustive test coverage already; changing its shape re-opens that surface) for a value only this one feature needs.
- *Compute server purely from current `ScoreState` (ignoring completed sets' exact game counts, just using `sets_a + sets_b` as a proxy for "games from past sets")*: rejected — mathematically wrong, since a set can end 6-0 (6 games) or 7-6 (13 games); using set-count as a stand-in for game-count produces the wrong rotation slot after the first set in the vast majority of matches.

## 2. Rotation math

**Decision**:
- Let `g` = total games completed so far (across the whole match, cumulative across sets — see Assumptions in spec.md).
- Singles: `slot = g mod 2` → `0` = Player A, `1` = Player B.
- Doubles: `slot = g mod 4` → `0` = Team A P1, `1` = Team B P1, `2` = Team A P2, `3` = Team B P2.
- Tie-break: let `base = g mod N` (N=2 or 4) be the slot that *would* have served the next ordinary game (i.e., the rotation is not reset when the tie-break starts). Let `p` = points already played in the tie-break so far (`points_a + points_b` from the current state). Offset `k = ceil(p / 2)` (point 1 → k=0, points 2–3 → k=1, points 4–5 → k=2, …). Current server slot = `(base + k) mod N`.

**Rationale**: This is the standard real-world tennis/padel serve rotation (confirmed against the user's rules verbatim: doubles cycle A1→B1→A2→B2, tie-break 1-then-2 alternation continuing the set's established order). The `ceil(p/2)` formula was verified by hand against the user's example: p=0→k=0 (server 1 serves point 1), p=1→k=1 (server changes after point 1), p=2,3→k=1... wait — recompute: p is points *already played*. p=0 (about to serve point 1) → k=0. p=1 (1 point played, about to serve point 2) → k=1 (server just changed, correct — alternates after the first point). p=2 (2 played, about to serve point 3) → k=1 (same server serves points 2 and 3 — wait, rule says alternate *every 2 points* after the first). Re-derived: point sequence should be server0: point1; server1: points 2,3; server0: points4,5; server1: points6,7… So for point number `n` (1-indexed, about to be served), `k(n) = 0` if `n=1`, else `ceil((n-1)/2)`. Using `p = points already played = n-1`: `k = 0` if `p=0`, else `ceil(p/2)`. Since `ceil(0/2)=0`, the single formula `k = ceil(p/2)` holds for all `p >= 0`. Confirmed correct for p=0,1,2,3,4,5,6 → k=0,1,1,2,2,3,3, matching the intended point-server mapping (pt1→k0, pt2-3→k1, pt4-5→k2, pt6-7→k3).

**Alternatives considered**: Hardcoding a lookup table of point-number → server-offset — rejected as needlessly less general and harder to unit-test exhaustively than a closed-form formula.

## 3. Doubles "Player 1 / Player 2" durability

**Decision**: Add a `slot: int` field (`0` or `1`) to the `Player` table, assigned at match-creation time in the order players were submitted in `team_a_players` / `team_b_players` (index 0 → slot 0 = "Player 1", index 1 → slot 1 = "Player 2"). `serialize_match_detail`'s player queries are updated to `order_by(Player.slot)` so retrieval order is durable and no longer incidental.

**Rationale**: Explore-agent research (`backend/src/models/player.py`) confirmed `Player.id` is a random `uuid.uuid4()`, not a sequential value, and the current read path (`match_service.py::serialize_match_detail`) has no `order_by` at all — so "who is Player 1" is currently undefined/fragile at the DB layer even though insertion order happens to match creation-request order today. A serve rotation that silently swaps which real person is "Player 1" between requests would produce a visibly wrong server, so this must be made durable, not left implicit. This is a one-column addition (not a new table), matching the spec's scope note.

**Alternatives considered**: Ordering by `Player.id` — rejected, IDs are random UUIDs, not sequential. Storing order only in in-memory request handling — rejected, doesn't survive reload (violates the app's existing "state survives refresh" constitution principle V).

## 4. Where "singles vs. doubles" comes from

**Decision**: `is_doubles = len(team_a_players) == 2` (equivalently `len(team_b_players) == 2`, since `CreateMatchRequest` already validates both teams have equal player counts, min 1 / max 2). This is **not** the same axis as `scoring_engine.models.MatchType` (`BEST_OF_1`/`BEST_OF_3`, which is about set count) — it must be passed into `derive_current_server` as a separate `is_doubles: bool` parameter, sourced from the already-loaded player lists at the service layer.

**Rationale**: Confirmed via `backend/src/api/schemas.py::CreateMatchRequest` (`team_a_players: list[str] = Field(min_length=1, max_length=2)`) — the codebase already treats "1 player per team" and "2 players per team" as the singles/doubles distinction; there is no separate `is_doubles` flag to introduce.

## 5. API surface

**Decision**: Extend the existing `ScoreStateSchema` (backend `api/schemas.py`) / `ScoreState` (frontend `api-client.ts`) — already nested inside `MatchDetail`, already returned by every mutating and read endpoint (`GET /matches/{id}`, `POST /points`, `POST /undo`, etc.) — with one new field:

```
server: { team: "A" | "B", player_name: string } | null
```

Resolved server-side to an actual player display name (not just a raw slot index), so the frontend stays purely presentational and doesn't need to know rotation rules — mirroring how `points_a_display` is already fully server-computed. `null` only in the theoretical case of an empty player roster (defensive; should not occur given existing match-creation validation).

**Rationale**: No new endpoint is needed (satisfies FR-004 — no manual override surface can exist if there's no mutating endpoint for it). Every screen that already renders `MatchDetail.score` picks up the new field automatically. This keeps the contract change minimal and additive — the same shape of change `is_tie_break` or `set_scores` previously introduced.

**Alternatives considered**: A separate `GET /matches/{id}/server` endpoint — rejected as unnecessary indirection; the spectator/live views already poll/re-fetch `MatchDetail` wholesale, so a second endpoint would only add a second round-trip and a second cache-consistency concern.

## 6. Frontend surfacing

**Decision**: Modify the single shared component `frontend/src/components/LiveScoreboard.tsx` (already rendered by both `matches/[matchId]/page.tsx` — organizer — and `matches/[matchId]/watch/page.tsx` — spectator) to show a small "serving" indicator next to the correct player name inside `TeamRow`.

**Rationale**: Because both the Live Scoring screen and the Spectator view already share this exact component and both already consume the same `MatchDetail.score` shape, this single change satisfies FR-001, FR-006, FR-007, and FR-009 (spectator parity, same refresh cycle, read-only) simultaneously with no spectator-specific code path to keep in sync.

**Alternatives considered**: Separate indicator components per screen — rejected, violates Constitution Principle III (no unneeded duplication) and risks the two views drifting out of sync.
