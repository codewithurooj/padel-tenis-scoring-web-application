"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import CopySpectatorLinkButton from "@/components/CopySpectatorLinkButton";
import LiveScoreboard from "@/components/LiveScoreboard";
import PausedBanner from "@/components/PausedBanner";
import ScoringControls from "@/components/ScoringControls";
import SpectatorQrCode from "@/components/SpectatorQrCode";
import {
  awardPoint,
  endMatch,
  getMatch,
  pauseMatch,
  resumeMatch,
  undoLastPoint,
  type ApiError,
  type MatchDetail,
  type TeamSide,
} from "@/lib/api-client";

function hasRecordedPoints(score: MatchDetail["score"]): boolean {
  return (
    score.points_a_display !== "Love" ||
    score.points_b_display !== "Love" ||
    score.games_a !== 0 ||
    score.games_b !== 0 ||
    score.sets_a !== 0 ||
    score.sets_b !== 0 ||
    score.is_tie_break
  );
}

export default function LiveScoringPage() {
  const { matchId } = useParams<{ matchId: string }>();
  const [match, setMatch] = useState<MatchDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    getMatch(matchId)
      .then((detail) => {
        if (!cancelled) setMatch(detail);
      })
      .catch((err: ApiError) => {
        if (!cancelled) setError(err.status === 404 ? "Match not found" : "Could not load match");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [matchId]);

  async function handlePoint(team: TeamSide, clientRequestId: string) {
    if (!match) return;
    try {
      const updated = await awardPoint(match.id, team, clientRequestId);
      setMatch(updated);
    } catch {
      setError("Could not record that point. Please try again.");
    }
  }

  async function handleUndo(clientRequestId: string) {
    if (!match) return;
    try {
      const updated = await undoLastPoint(match.id, clientRequestId);
      setMatch(updated);
    } catch {
      setError("Could not undo the last point. Please try again.");
    }
  }

  async function handleEnd() {
    if (!match) return;
    try {
      const updated = await endMatch(match.id);
      setMatch(updated);
    } catch {
      setError("Could not end the match. Please try again.");
    }
  }

  async function handlePause() {
    if (!match) return;
    try {
      const updated = await pauseMatch(match.id);
      setMatch(updated);
    } catch {
      setError("Could not pause the match. Please try again.");
    }
  }

  async function handleResume() {
    if (!match) return;
    try {
      const updated = await resumeMatch(match.id);
      setMatch(updated);
    } catch {
      setError("Could not resume the match. Please try again.");
    }
  }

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
        <Link
          href="/"
          className="mt-2 min-h-[44px] rounded-full bg-court-500 px-6 py-3 font-display text-lg font-semibold text-ink-950"
        >
          Back to Matches
        </Link>
      </div>
    );
  }

  const winConditionReached = match.score.winner !== null;
  const isCompleted = match.status === "COMPLETED";
  const isPaused = match.status === "PAUSED";
  const canScore = match.status === "ONGOING" && !winConditionReached;
  const canUndo = match.status === "ONGOING" && hasRecordedPoints(match.score);
  const canEnd = match.status === "ONGOING" && winConditionReached;
  const canPause = match.status === "ONGOING" && !winConditionReached;
  const canResume = isPaused;

  return (
    <div className="flex flex-1 flex-col">
      <header className="sticky top-0 z-10 border-b border-ink-700 bg-ink-950/95 px-5 pb-3 pt-6 backdrop-blur">
        <div className="mx-auto flex w-full max-w-4xl items-center gap-3">
          <Link
            href="/"
            className="flex min-h-[44px] min-w-[44px] items-center justify-center rounded-full text-2xl text-chalk-300 active:bg-ink-800"
            aria-label="Back to matches"
          >
            ‹
          </Link>
          <div className="min-w-0 flex-1">
            <p className="truncate text-xs uppercase tracking-widest text-chalk-500">
              {match.match_name || "Live Scoring"}
            </p>
            <p className="truncate font-display text-lg font-bold text-chalk-50">
              {match.team_a_name} <span className="text-chalk-500">vs</span> {match.team_b_name}
            </p>
          </div>
          <SpectatorQrCode matchId={match.id} />
          <CopySpectatorLinkButton matchId={match.id} />
          <StatusPill status={match.status} />
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col gap-5 px-5 py-6">
        {error && (
          <p role="alert" className="text-center text-sm font-medium text-danger-400">
            {error}
          </p>
        )}

        {isPaused && <PausedBanner />}

        {winConditionReached && match.status === "ONGOING" && (
          <div className="rounded-xl border border-court-500/50 bg-court-500/10 px-4 py-3 text-center">
            <p className="font-display text-lg font-bold text-court-300">
              {match.score.winner === "A" ? match.team_a_name : match.team_b_name} won the match
            </p>
          </div>
        )}

        <LiveScoreboard match={match} />

        <div className="flex-1" />

        <ScoringControls
          teamAName={match.team_a_name}
          teamBName={match.team_b_name}
          canScore={canScore}
          canUndo={canUndo}
          canEnd={canEnd}
          canPause={canPause}
          canResume={canResume}
          isCompleted={isCompleted}
          onPoint={handlePoint}
          onUndo={handleUndo}
          onEnd={handleEnd}
          onPause={handlePause}
          onResume={handleResume}
        />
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
