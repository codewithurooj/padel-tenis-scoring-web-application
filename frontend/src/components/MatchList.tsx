import Link from "next/link";
import type { MatchSummary } from "@/lib/api-client";

const STATUS_STYLES: Record<MatchSummary["status"], string> = {
  ONGOING: "bg-court-500/15 text-court-300 border-court-500/40",
  PAUSED: "bg-gold-500/15 text-gold-400 border-gold-500/40",
  COMPLETED: "bg-chalk-500/10 text-chalk-300 border-chalk-500/30",
};

const STATUS_LABELS: Record<MatchSummary["status"], string> = {
  ONGOING: "Live",
  PAUSED: "Paused",
  COMPLETED: "Completed",
};

export default function MatchList({ matches }: { matches: MatchSummary[] }) {
  return (
    <div className="flex flex-col gap-3">
      {matches.map((match) => (
        <Link
          key={match.id}
          href={`/matches/${match.id}`}
          className="block min-h-[44px] rounded-xl border border-ink-700 bg-ink-850 px-4 py-4 transition-colors hover:border-ink-600 active:bg-ink-800"
        >
          <div className="flex items-center justify-between gap-3">
            <span
              className={`shrink-0 rounded-full border px-2.5 py-1 text-[11px] font-bold uppercase tracking-wider ${STATUS_STYLES[match.status]}`}
            >
              {STATUS_LABELS[match.status]}
            </span>
            {match.match_name && (
              <span className="truncate text-xs uppercase tracking-wide text-chalk-500">
                {match.match_name}
              </span>
            )}
          </div>

          <div className="mt-3">
            <p className="truncate font-display text-xl font-semibold text-court-300">
              {match.team_a_name}
            </p>
            <p className="mt-0.5 truncate font-display text-xl font-semibold text-clay-300">
              {match.team_b_name}
            </p>
          </div>
        </Link>
      ))}
    </div>
  );
}
