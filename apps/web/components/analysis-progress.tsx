import { labelFor } from "@/lib/analysis/presentation";
import type { Analysis } from "@/lib/api/contracts";

export function AnalysisProgress({
  analysis,
  elapsedSeconds,
}: {
  analysis: Analysis | null;
  elapsedSeconds: number;
}) {
  const status = analysis?.status ?? "queued";
  return (
    <section
      aria-live="polite"
      className="rounded-3xl border border-white/10 bg-white/6 p-7 text-center"
      role="status"
    >
      <span className="mx-auto block size-11 animate-pulse rounded-full border-4 border-indigo-400 border-t-transparent motion-reduce:animate-none" aria-hidden="true" />
      <p className="mt-5 text-xs font-semibold uppercase tracking-[0.2em] text-indigo-300">
        {labelFor(status)}
      </p>
      <h1 className="mt-2 text-2xl font-semibold text-white">
        {status === "processing" ? "Analyzing repository signals" : "Waiting for a worker"}
      </h1>
      <p className="mx-auto mt-3 max-w-xl text-sm leading-6 text-slate-400">
        {status === "processing"
          ? "Inventory, source structure, quality findings, and deterministic scores are being prepared."
          : "The request is queued and will begin as soon as a worker is available."}
      </p>
      <p className="mt-5 text-sm tabular-nums text-slate-300">
        Elapsed: {Math.floor(elapsedSeconds / 60)}:{String(elapsedSeconds % 60).padStart(2, "0")}
      </p>
      {elapsedSeconds >= 60 ? (
        <p className="mx-auto mt-3 max-w-lg text-xs leading-5 text-slate-500">
          Larger repositories can take several minutes. You can leave this tab open while the
          bounded analysis continues.
        </p>
      ) : null}
    </section>
  );
}
