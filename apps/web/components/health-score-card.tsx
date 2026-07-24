import { labelFor } from "@/lib/analysis/presentation";
import type { AnalysisResult } from "@/lib/api/contracts";

export function HealthScoreCard({ health }: { health: NonNullable<AnalysisResult["health_score"]> }) {
  return (
    <section className="grid gap-5 rounded-3xl border border-indigo-400/20 bg-indigo-500/10 p-6 md:grid-cols-[auto_1fr]">
      <div
        aria-label={`Repository health score: ${health.overall_score} out of 100`}
        className="grid size-36 place-items-center rounded-full border-[10px] border-indigo-400 bg-slate-950 shadow-xl shadow-indigo-950/40"
        role="img"
      >
        <span className="text-center">
          <strong className="block text-4xl text-white">{health.overall_score}</strong>
          <span className="text-xs text-slate-400">out of 100</span>
        </span>
      </div>
      <div className="self-center">
        <p className="text-sm font-semibold uppercase tracking-wider text-indigo-300">
          {labelFor(health.health_band)}
        </p>
        <h2 className="mt-2 text-2xl font-semibold text-white">Repository health</h2>
        <p className="mt-2 text-sm leading-6 text-slate-300">{health.health_band_message}</p>
        <p className="mt-4 text-sm text-slate-400">
          Confidence: <strong className="text-slate-200">{labelFor(health.confidence)}</strong>
        </p>
        <p className="mt-2 text-xs leading-5 text-slate-500">
          This score is a deterministic onboarding and readiness heuristic, not an absolute measure of software quality.
        </p>
      </div>
    </section>
  );
}
