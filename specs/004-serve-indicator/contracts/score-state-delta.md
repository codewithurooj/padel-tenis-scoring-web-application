# Contract delta: `ScoreState` gains `server`

Base contract: `specs/002-match-management/contracts/openapi.yaml`, `components.schemas.ScoreState` (lines 242-258). This feature adds one field to that schema — no endpoints added, removed, or renamed. Every existing endpoint that returns `MatchDetail` (`GET /matches/{id}`, `POST /matches`, `POST /matches/{id}/points`, `POST /matches/{id}/undo`, `POST /matches/{id}/pause`, `POST /matches/{id}/resume`, `POST /matches/{id}/end`) automatically carries the new field since they all nest `ScoreState` under `MatchDetail.score`.

## Updated `ScoreState` schema

```yaml
ScoreState:
  type: object
  required: [points_a_display, points_b_display, games_a, games_b, sets_a, sets_b, is_tie_break, winner, server]
  properties:
    points_a_display: { type: string }
    points_b_display: { type: string }
    games_a: { type: integer }
    games_b: { type: integer }
    sets_a: { type: integer }
    sets_b: { type: integer }
    is_tie_break: { type: boolean }
    winner:
      allOf: [{ $ref: '#/components/schemas/TeamSide' }]
      nullable: true
    server:
      allOf: [{ $ref: '#/components/schemas/ServerInfo' }]
      nullable: true
      description: >
        The player currently due to serve, fully derived from game/point
        state. Always non-null in practice once a match has been created
        (game 1's server is well-defined); nullable only for schema
        completeness. No endpoint exists to set or override this value.

ServerInfo:
  type: object
  required: [team, player_name]
  properties:
    team:
      allOf: [{ $ref: '#/components/schemas/TeamSide' }]
    player_name:
      type: string
      description: Display name of the player currently serving, resolved server-side.
```

## Contract test additions

Following the existing precedent in `backend/tests/contract/` (one file per endpoint concern, e.g. `test_award_point_contract.py`):

- Extend `test_create_match_contract.py` / `test_create_match_singles_contract.py` assertions to check the initial response's `score.server` matches game-1's expected starting server (Team A / Team A's first submitted player) for both singles and doubles.
- Extend `test_award_point_contract.py` and `test_undo_contract.py` to assert `score.server` is present and well-formed (`team` ∈ {A,B}, non-empty `player_name`) after each point/undo — full rotation-correctness coverage lives in scoring-engine unit tests (`backend/tests/unit/test_serve.py`), not contract tests, per Constitution Principle VI (contract tests validate the API shape/boundary, not exhaustive business-rule permutations).

No request-side (`CreateMatchRequest`, `PointRequest`, `IdempotentActionRequest`) schema changes — this feature is response-only, consistent with FR-004 (no manual override).
