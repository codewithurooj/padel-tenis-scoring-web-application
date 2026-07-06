"use client";

import type { TeamSide } from "@/lib/api-client";

export interface ScoringControlsProps {
  teamAName: string;
  teamBName: string;
  canScore: boolean;
  canUndo: boolean;
  canEnd: boolean;
  canPause: boolean;
  canResume: boolean;
  isCompleted: boolean;
  onPoint: (team: TeamSide, clientRequestId: string) => void;
  onUndo: (clientRequestId: string) => void;
  onEnd: () => void;
  onPause: () => void;
  onResume: () => void;
}

function newClientRequestId(): string {
  return crypto.randomUUID();
}

export default function ScoringControls({
  teamAName,
  teamBName,
  canScore,
  canUndo,
  canEnd,
  canPause,
  canResume,
  isCompleted,
  onPoint,
  onUndo,
  onEnd,
  onPause,
  onResume,
}: ScoringControlsProps) {
  return (
    <div className="flex flex-col gap-3">
      <div className="grid grid-cols-2 gap-3">
        <button
          type="button"
          onClick={() => onPoint("A", newClientRequestId())}
          disabled={!canScore}
          className="min-h-[64px] rounded-xl bg-court-500 font-display text-xl font-bold text-ink-950 transition-colors active:bg-court-600 disabled:cursor-not-allowed disabled:bg-ink-700 disabled:text-chalk-500"
        >
          Point {teamAName}
        </button>
        <button
          type="button"
          onClick={() => onPoint("B", newClientRequestId())}
          disabled={!canScore}
          className="min-h-[64px] rounded-xl bg-clay-500 font-display text-xl font-bold text-ink-950 transition-colors active:bg-clay-600 disabled:cursor-not-allowed disabled:bg-ink-700 disabled:text-chalk-500"
        >
          Point {teamBName}
        </button>
      </div>

      <button
        type="button"
        onClick={() => onUndo(newClientRequestId())}
        disabled={!canUndo}
        className="min-h-[44px] rounded-lg border border-ink-600 bg-ink-850 font-semibold text-chalk-200 transition-colors active:bg-ink-800 disabled:cursor-not-allowed disabled:border-ink-700 disabled:text-chalk-700"
      >
        Undo last point
      </button>

      {canResume ? (
        <button
          type="button"
          onClick={onResume}
          className="min-h-[44px] rounded-lg border border-court-500/50 bg-court-500/10 font-semibold text-court-300 transition-colors active:bg-court-500/20"
        >
          Resume match
        </button>
      ) : (
        <button
          type="button"
          onClick={onPause}
          disabled={!canPause}
          className="min-h-[44px] rounded-lg border border-ink-600 bg-ink-850 font-semibold text-chalk-200 transition-colors active:bg-ink-800 disabled:cursor-not-allowed disabled:border-ink-700 disabled:text-chalk-700"
        >
          Pause match
        </button>
      )}

      <button
        type="button"
        onClick={onEnd}
        disabled={!canEnd}
        className="min-h-[44px] rounded-lg border border-danger-500/50 bg-danger-500/10 font-display text-lg font-bold uppercase tracking-wide text-danger-400 transition-colors active:bg-danger-500/20 disabled:cursor-not-allowed disabled:border-ink-700 disabled:bg-ink-850 disabled:text-chalk-700"
      >
        {isCompleted ? "Match Ended" : "End match"}
      </button>
    </div>
  );
}
