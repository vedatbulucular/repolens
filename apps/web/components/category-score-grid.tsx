import { labelFor } from "@/lib/analysis/presentation";
import type { CategoryScore } from "@/lib/api/contracts";

export function CategoryScoreGrid({ scores }: { scores: CategoryScore[] }) {
  return (
    <section aria-labelledby="category-scores-title">
      <h2 className="section-title" id="category-scores-title">Category scores</h2>
      <div className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {scores.map((item) => (
          <article className="panel" key={item.category}>
            <div className="flex items-start justify-between gap-4">
              <h3 className="font-semibold text-white">{labelFor(item.category)}</h3>
              <strong className="text-2xl text-indigo-300">{item.score}</strong>
            </div>
            <div
              aria-label={`${labelFor(item.category)} score`}
              aria-valuemax={100}
              aria-valuemin={0}
              aria-valuenow={item.score}
              className="mt-4 h-2 overflow-hidden rounded-full bg-slate-800"
              role="progressbar"
            >
              <span className="block h-full rounded-full bg-indigo-400" style={{ width: `${item.score}%` }} />
            </div>
            <dl className="mt-5 grid grid-cols-2 gap-3 text-xs">
              <div><dt className="text-slate-500">Weight</dt><dd className="mt-1 text-slate-200">{item.weight}%</dd></div>
              <div><dt className="text-slate-500">Penalty</dt><dd className="mt-1 text-slate-200">{item.penalty_total}</dd></div>
              <div><dt className="text-slate-500">Improvements</dt><dd className="mt-1 text-slate-200">{item.improvement_finding_count}</dd></div>
              <div><dt className="text-slate-500">Positive signals</dt><dd className="mt-1 text-slate-200">{item.positive_signal_count}</dd></div>
            </dl>
          </article>
        ))}
      </div>
    </section>
  );
}
