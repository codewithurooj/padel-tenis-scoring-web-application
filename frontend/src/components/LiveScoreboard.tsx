import type { MatchDetail } from "@/lib/api-client";

const DEUCE_LABELS = new Set(["Deuce"]);

function isAdvantage(label: string): boolean {
  return label.startsWith("Advantage");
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
        <span className="text-center text-[11px] font-bold uppercase tracking-widest text-chalk-500">
          {score.is_tie_break ? "Tie-break" : "Points"}
        </span>

        <TeamRow
          accent="court"
          teamName={match.team_a_name}
          players={match.team_a_players}
          sets={score.sets_a}
          games={score.games_a}
          pointLabel={score.points_a_display}
        />

        <div className="col-span-3 h-px bg-ink-700" />

        <TeamRow
          accent="clay"
          teamName={match.team_b_name}
          players={match.team_b_players}
          sets={score.sets_b}
          games={score.games_b}
          pointLabel={score.points_b_display}
        />
      </div>

      {showBanner && (
        <div className="mt-4 rounded-lg bg-gold-500/10 py-3 text-center">
          <p className="font-display text-3xl font-bold uppercase tracking-wide text-gold-400">
            {score.points_a_display === "Deuce"
              ? "Deuce"
              : isAdvantage(score.points_a_display)
                ? `Advantage ${score.points_a_display.endsWith("A") ? match.team_a_name : match.team_b_name}`
                : null}
          </p>
        </div>
      )}
    </div>
  );
}

function TeamRow({
  accent,
  teamName,
  players,
  sets,
  games,
  pointLabel,
}: {
  accent: "court" | "clay";
  teamName: string;
  players: [string, string];
  sets: number;
  games: number;
  pointLabel: string;
}) {
  const nameColor = accent === "court" ? "text-court-300" : "text-clay-300";
  const digitColor = accent === "court" ? "text-court-400" : "text-clay-400";
  return (
    <>
      <div className="min-w-0 text-left">
        <p className={`truncate font-display text-lg font-bold sm:text-xl ${nameColor}`}>
          {teamName}
        </p>
        <p className="truncate text-xs text-chalk-500">{players.join(" / ")}</p>
        <p className="mt-1 text-xs font-semibold uppercase tracking-wide text-chalk-500">
          Sets {sets}
        </p>
      </div>
      <span className={`text-center font-display text-5xl font-bold tabular-nums sm:text-7xl ${digitColor}`}>
        {games}
      </span>
      <span className="text-center font-display text-5xl font-bold tabular-nums text-chalk-50 sm:text-7xl">
        {pointLabel}
      </span>
    </>
  );
}
