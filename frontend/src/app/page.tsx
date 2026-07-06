"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import MatchList from "@/components/MatchList";
import { listMatches, type MatchSummary } from "@/lib/api-client";

export default function HomePage() {
  const [ongoing, setOngoing] = useState<MatchSummary[]>([]);
  const [past, setPast] = useState<MatchSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    Promise.all([listMatches("ONGOING"), listMatches("PAUSED"), listMatches("COMPLETED")])
      .then(([ongoingMatches, pausedMatches, pastMatches]) => {
        if (cancelled) return;
        const ongoingAndPaused = [...ongoingMatches, ...pausedMatches].sort(
          (a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime()
        );
        setOngoing(ongoingAndPaused);
        setPast(pastMatches);
        setError(null);
      })
      .catch(() => {
        if (!cancelled) setError("Could not load matches. Please try again.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="flex flex-1 flex-col">
      <header className="sticky top-0 z-10 border-b border-ink-700 bg-ink-950/95 px-5 pb-4 pt-6 backdrop-blur">
        <div className="mx-auto flex w-full max-w-4xl items-center justify-between">
          <div>
            <p className="text-xs font-bold uppercase tracking-[0.2em] text-court-400">
              Courtside
            </p>
            <h1 className="font-display text-3xl font-bold text-chalk-50">Matches</h1>
          </div>
          <Link
            href="/matches/new"
            className="flex min-h-[44px] items-center justify-center rounded-full bg-clay-500 px-5 font-display text-lg font-semibold text-ink-950 transition-colors active:bg-clay-600"
          >
            + New Match
          </Link>
        </div>
      </header>

      <main className="mx-auto w-full max-w-4xl flex-1 px-5 py-6">
        {error && (
          <p role="alert" className="mb-4 text-center text-sm font-medium text-danger-400">
            {error}
          </p>
        )}

        {loading ? (
          <p className="px-4 py-6 text-center text-sm text-chalk-500">Loading matches…</p>
        ) : (
          <>
            <Section title="Ongoing Matches" emptyLabel="No matches in progress.">
              {ongoing.length > 0 && <MatchList matches={ongoing} />}
            </Section>

            <Section title="Past Matches" emptyLabel="No completed matches yet.">
              {past.length > 0 && <MatchList matches={past} />}
            </Section>
          </>
        )}
      </main>
    </div>
  );
}

function Section({
  title,
  emptyLabel,
  children,
}: {
  title: string;
  emptyLabel: string;
  children: React.ReactNode;
}) {
  const hasChildren = Array.isArray(children)
    ? children.some(Boolean)
    : Boolean(children);
  return (
    <section className="mb-8">
      <h2 className="mb-3 text-xs font-bold uppercase tracking-[0.2em] text-chalk-500">
        {title}
      </h2>
      {hasChildren ? (
        children
      ) : (
        <p className="rounded-xl border border-dashed border-ink-700 px-4 py-6 text-center text-sm text-chalk-500">
          {emptyLabel}
        </p>
      )}
    </section>
  );
}
