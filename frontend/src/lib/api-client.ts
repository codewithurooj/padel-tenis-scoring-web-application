/** Typed fetch wrapper matching contracts/openapi.yaml (T020). */

export type MatchType = "BEST_OF_1" | "BEST_OF_3";
export type MatchStatus = "ONGOING" | "PAUSED" | "COMPLETED";
export type TeamSide = "A" | "B";

export interface ServerInfo {
  team: TeamSide;
  player_name: string;
}

export interface ScoreState {
  points_a_display: string;
  points_b_display: string;
  games_a: number;
  games_b: number;
  sets_a: number;
  sets_b: number;
  is_tie_break: boolean;
  winner: TeamSide | null;
  server: ServerInfo | null;
}

export interface MatchSummary {
  id: string;
  match_name: string | null;
  team_a_name: string;
  team_b_name: string;
  status: MatchStatus;
  created_at: string;
}

export interface SetScore {
  games_a: number;
  games_b: number;
  tie_break_loser_points: number | null;
}

export interface MatchDetail extends MatchSummary {
  match_type: MatchType;
  tie_break_enabled: boolean;
  team_a_players: string[];
  team_b_players: string[];
  score: ScoreState;
  set_scores: SetScore[];
}

export interface CreateMatchRequest {
  match_name?: string | null;
  team_a_name: string;
  team_b_name: string;
  team_a_players: string[];
  team_b_players: string[];
  match_type: MatchType;
  tie_break_enabled: boolean;
}

export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(status: number, detail: unknown) {
    super(typeof detail === "string" ? detail : `Request failed with status ${status}`);
    this.status = status;
    this.detail = detail;
  }
}

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") || "/api/v1";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
    cache: "no-store",
  });

  if (!res.ok) {
    const body = await res.json().catch(() => undefined);
    throw new ApiError(res.status, body?.detail);
  }

  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export function createMatch(payload: CreateMatchRequest): Promise<MatchDetail> {
  return request<MatchDetail>("/matches", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listMatches(status?: MatchStatus): Promise<MatchSummary[]> {
  const query = status ? `?status=${status}` : "";
  return request<MatchSummary[]>(`/matches${query}`);
}

export function getMatch(matchId: string): Promise<MatchDetail> {
  return request<MatchDetail>(`/matches/${matchId}`);
}

export function awardPoint(
  matchId: string,
  team: TeamSide,
  clientRequestId: string
): Promise<MatchDetail> {
  return request<MatchDetail>(`/matches/${matchId}/points`, {
    method: "POST",
    body: JSON.stringify({ team, client_request_id: clientRequestId }),
  });
}

export function undoLastPoint(
  matchId: string,
  clientRequestId: string
): Promise<MatchDetail> {
  return request<MatchDetail>(`/matches/${matchId}/undo`, {
    method: "POST",
    body: JSON.stringify({ client_request_id: clientRequestId }),
  });
}

export function pauseMatch(matchId: string): Promise<MatchDetail> {
  return request<MatchDetail>(`/matches/${matchId}/pause`, { method: "POST" });
}

export function resumeMatch(matchId: string): Promise<MatchDetail> {
  return request<MatchDetail>(`/matches/${matchId}/resume`, { method: "POST" });
}

export function endMatch(matchId: string): Promise<MatchDetail> {
  return request<MatchDetail>(`/matches/${matchId}/end`, { method: "POST" });
}
