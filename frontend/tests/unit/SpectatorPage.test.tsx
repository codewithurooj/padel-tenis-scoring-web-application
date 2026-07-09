import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ApiError, type MatchDetail } from "@/lib/api-client";
import SpectatorPage from "@/app/matches/[matchId]/watch/page";

vi.mock("next/navigation", () => ({
  useParams: () => ({ matchId: "11111111-1111-1111-1111-111111111111" }),
}));

const getMatchMock = vi.hoisted(() => vi.fn());
vi.mock("@/lib/api-client", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api-client")>("@/lib/api-client");
  return { ...actual, getMatch: getMatchMock };
});

function buildMatch(overrides: Partial<MatchDetail> = {}): MatchDetail {
  return {
    id: "11111111-1111-1111-1111-111111111111",
    match_name: "Test Match",
    team_a_name: "Team A",
    team_b_name: "Team B",
    status: "ONGOING",
    created_at: new Date().toISOString(),
    match_type: "BEST_OF_1",
    tie_break_enabled: true,
    team_a_players: ["Alice", "Ana"],
    team_b_players: ["Bea", "Bella"],
    score: {
      points_a_display: "15",
      points_b_display: "Love",
      games_a: 0,
      games_b: 0,
      sets_a: 0,
      sets_b: 0,
      is_tie_break: false,
      winner: null,
      server: { team: "A", player_name: "Alice" },
    },
    set_scores: [],
    ...overrides,
  };
}

const NO_MUTATING_CONTROLS = [/^Point /, "Undo last point", "Pause match", "Resume match", "End match"];

describe("SpectatorPage", () => {
  it("renders no scoring controls for an ONGOING match", async () => {
    getMatchMock.mockResolvedValueOnce(buildMatch({ status: "ONGOING" }));
    render(<SpectatorPage />);

    await waitFor(() => expect(screen.getByText("Team A")).toBeInTheDocument());
    for (const name of NO_MUTATING_CONTROLS) {
      expect(screen.queryByRole("button", { name })).not.toBeInTheDocument();
    }
  });

  it("renders no scoring controls and a paused indication for a PAUSED match", async () => {
    getMatchMock.mockResolvedValueOnce(buildMatch({ status: "PAUSED" }));
    render(<SpectatorPage />);

    await waitFor(() => expect(screen.getByText(/Match Paused/i)).toBeInTheDocument());
    for (const name of NO_MUTATING_CONTROLS) {
      expect(screen.queryByRole("button", { name })).not.toBeInTheDocument();
    }
  });

  it("renders no scoring controls for a COMPLETED match", async () => {
    getMatchMock.mockResolvedValueOnce(
      buildMatch({
        status: "COMPLETED",
        score: {
          points_a_display: "Love",
          points_b_display: "Love",
          games_a: 6,
          games_b: 4,
          sets_a: 1,
          sets_b: 0,
          is_tie_break: false,
          winner: "A",
          server: { team: "A", player_name: "Alice" },
        },
      })
    );
    render(<SpectatorPage />);

    await waitFor(() => expect(screen.getByText(/Completed/i)).toBeInTheDocument());
    for (const name of NO_MUTATING_CONTROLS) {
      expect(screen.queryByRole("button", { name })).not.toBeInTheDocument();
    }
  });

  it("shows a 'Match not found' message on a 404", async () => {
    getMatchMock.mockRejectedValueOnce(new ApiError(404, "No match with this id"));
    render(<SpectatorPage />);

    await waitFor(() => expect(screen.getByText("Match not found")).toBeInTheDocument());
    for (const name of NO_MUTATING_CONTROLS) {
      expect(screen.queryByRole("button", { name })).not.toBeInTheDocument();
    }
  });

  it("never renders the organizer's spectator-sharing QR code (FR-005)", async () => {
    getMatchMock.mockResolvedValueOnce(buildMatch({ status: "ONGOING" }));
    render(<SpectatorPage />);

    await waitFor(() => expect(screen.getByText("Team A")).toBeInTheDocument());
    expect(
      screen.queryByLabelText(/scan to open the spectator view/i)
    ).not.toBeInTheDocument();
  });
});
