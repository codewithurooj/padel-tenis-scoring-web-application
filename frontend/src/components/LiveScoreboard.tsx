import type { MatchDetail, SetScore } from "@/lib/api-client";

const DEUCE_LABELS = new Set(["Deuce"]);

function isAdvantage(label: string): boolean {
  return label.startsWith("Advantage");
}

function formatSetScore(set: SetScore): string {
  if (set.tie_break_loser_points === null) {
    return `${set.games_a}-${set.games_b}`;
  }
  // The tie-break-decided set always has a 7-6 (in some order); the "(N)"
  // annotation attaches to the loser's game count, i.e. whichever side has 6.
  return set.games_a === 6
    ? `${set.games_a}(${set.tie_break_loser_points})-${set.games_b}`
    : `${set.games_a}-${set.games_b}(${set.tie_break_loser_points})`;
}

export default function LiveScoreboard({ match }: { match: MatchDetail }) {
  const { score } = match;
  const showBanner =
    DEUCE_LABELS.has(score.points_a_display) || isAdvantage(score.points_a_display);

  return (
    <div className="rounded-2xl border border-ink-700 bg-ink-900 p-4 sm:p-6">
      <div className="grid grid-cols-[1fr_auto_auto] items-center gap-x-3 gap-y-2">
        <span />
        <span className="text-center text-[11px] font-bold uppercase tracking-widest text-chalk-500">
          Games
        </span>
        <span
          data-testid="points-header"
          className="text-center text-[11px] font-bold uppercase tracking-widest text-chalk-500"
        >
          {score.is_tie_break ? "Tie-break" : "Points"}
        </span>

        <TeamRow
          side="a"
          accent="court"
          teamName={match.team_a_name}
          players={match.team_a_players}
          sets={score.sets_a}
          games={score.games_a}
          pointLabel={score.points_a_display}
          servingPlayerName={score.server?.team === "A" ? score.server.player_name : undefined}
        />

        <div className="col-span-3 h-px bg-ink-700" />

        <TeamRow
          side="b"
          accent="clay"
          teamName={match.team_b_name}
          players={match.team_b_players}
          sets={score.sets_b}
          games={score.games_b}
          pointLabel={score.points_b_display}
          servingPlayerName={score.server?.team === "B" ? score.server.player_name : undefined}
        />
      </div>

      {showBanner && (
        <div
          data-testid="deuce-advantage-banner"
          className="mt-4 rounded-lg bg-gold-500/10 py-3 text-center"
        >
          <p className="font-display text-3xl font-bold uppercase tracking-wide text-gold-400">
            {score.points_a_display === "Deuce"
              ? "Deuce"
              : isAdvantage(score.points_a_display)
                ? `Advantage ${score.points_a_display.endsWith("A") ? match.team_a_name : match.team_b_name}`
                : null}
          </p>
        </div>
      )}

      {match.set_scores.length > 0 && (
        <p data-testid="set-breakdown" className="mt-4 text-center text-sm text-chalk-300">
          {match.set_scores.map((set) => formatSetScore(set)).join(", ")}
        </p>
      )}
    </div>
  );
}

function TeamRow({
  side,
  accent,
  teamName,
  players,
  sets,
  games,
  pointLabel,
  servingPlayerName,
}: {
  side: "a" | "b";
  accent: "court" | "clay";
  teamName: string;
  players: string[];
  sets: number;
  games: number;
  pointLabel: string;
  servingPlayerName?: string;
}) {
  const nameColor = accent === "court" ? "text-court-300" : "text-clay-300";
  const digitColor = accent === "court" ? "text-court-400" : "text-clay-400";
  return (
    <>
      <div className="min-w-0 text-left">
        <p className={`truncate font-display text-lg font-bold sm:text-xl ${nameColor}`}>
          {teamName}
        </p>
        <p className="truncate text-xs text-chalk-500" data-testid={`players-${side}`}>
          {players.map((player, index) => (
            <span key={player}>
              {index > 0 && " / "}
              {player === servingPlayerName ? (
                <span
                  data-testid={`serving-${side}`}
                  className={`font-semibold ${nameColor}`}
                  aria-label={`${player} is serving`}
                >
                  ● {player}
                </span>
              ) : (
                player
              )}
            </span>
          ))}
        </p>
        <p
          data-testid={`sets-${side}`}
          className="mt-1 text-xs font-semibold uppercase tracking-wide text-chalk-500"
        >
          Sets {sets}
        </p>
      </div>
      <span
        data-testid={`games-${side}`}
        className={`text-center font-display text-5xl font-bold tabular-nums sm:text-7xl ${digitColor}`}
      >
        {games}
      </span>
      <span
        data-testid={`points-${side}`}
        className="text-center font-display text-5xl font-bold tabular-nums text-chalk-50 sm:text-7xl"
      >
        {pointLabel}
      </span>
    </>
  );
}
