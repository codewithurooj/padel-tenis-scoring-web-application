"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import LiveScoreboard from "@/components/LiveScoreboard";
import PausedBanner from "@/components/PausedBanner";
import { getMatch, type ApiError, type MatchDetail } from "@/lib/api-client";

const POLL_INTERVAL_MS = 3000;

export default function SpectatorPage() {
  const { matchId } = useParams<{ matchId: string }>();
  const [match, setMatch] = useState<MatchDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    function poll() {
      getMatch(matchId)
        .then((detail) => {
          if (!cancelled) {
            setMatch(detail);
            setError(null);
          }
        })
        .catch((err: ApiError) => {
          if (!cancelled) setError(err.status === 404 ? "Match not found" : "Could not load match");
        })
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
    }

    poll();
    const intervalId = setInterval(poll, POLL_INTERVAL_MS);
    return () => {
      cancelled = true;
      clearInterval(intervalId);
    };
  }, [matchId]);

  if (loading) {
    return (
      <div className="flex flex-1 items-center justify-center px-6 text-chalk-500">
        Loading match…
      </div>
    );
  }

  if (!match) {
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-4 px-6 text-center">
        <p className="font-display text-3xl font-bold text-chalk-50">
          {error ?? "Match not found"}
        </p>
      </div>
    );
  }

  const isPaused = match.status === "PAUSED";

  return (
    <div className="flex flex-1 flex-col">
      <header className="sticky top-0 z-10 border-b border-ink-700 bg-ink-950/95 px-5 pb-3 pt-6 backdrop-blur">
        <div className="mx-auto flex w-full max-w-4xl items-center gap-3">
          <div className="min-w-0 flex-1">
            <p className="truncate text-xs uppercase tracking-widest text-chalk-500">
              {match.match_name || "Spectator View"}
            </p>
          </div>
          <StatusPill status={match.status} />
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col gap-5 px-5 py-6">
        {isPaused && <PausedBanner />}

        <LiveScoreboard match={match} />
      </main>
    </div>
  );
}

function StatusPill({ status }: { status: MatchDetail["status"] }) {
  const label = status === "COMPLETED" ? "Completed" : status === "PAUSED" ? "Paused" : "Live";
  const style =
    status === "COMPLETED"
      ? "bg-chalk-500/10 text-chalk-300 border-chalk-500/30"
      : status === "PAUSED"
        ? "bg-gold-500/15 text-gold-400 border-gold-500/40"
        : "bg-court-500/15 text-court-300 border-court-500/40";
  return (
    <span
      className={`shrink-0 rounded-full border px-2.5 py-1 text-[11px] font-bold uppercase tracking-wider ${style}`}
    >
      {label}
    </span>
  );
}
