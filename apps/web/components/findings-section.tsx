"use client";

import { useMemo, useState } from "react";

import { codeLabel, labelFor } from "@/lib/analysis/presentation";
import type { QualityFinding } from "@/lib/api/contracts";

type Filter = "all" | "high" | "medium" | "low" | "positive";
const severityOrder: Record<string, number> = { high: 0, medium: 1, low: 2, info: 3 };

export function FindingsSection({ findings }: { findings: QualityFinding[] }) {
  const [filter, setFilter] = useState<Filter>("all");
  const ordered = useMemo(
    () =>
      [...findings]
        .filter((item) =>
          filter === "all"
            ? true
            : filter === "positive"
              ? item.severity === "info"
              : item.severity === filter,
        )
        .sort(
          (left, right) =>
            (severityOrder[left.severity] ?? 99) - (severityOrder[right.severity] ?? 99) ||
            left.category.localeCompare(right.category) ||
            left.code.localeCompare(right.code),
        ),
    [filter, findings],
  );

  return (
    <section aria-labelledby="findings-title">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h2 className="section-title" id="findings-title">Quality findings</h2>
          <p className="mt-2 text-sm text-slate-400">Improvement opportunities and verified positive signals.</p>
        </div>
        <div aria-label="Filter findings" className="flex flex-wrap gap-2" role="group">
          {(["all", "high", "medium", "low", "positive"] as const).map((option) => (
            <button
              aria-pressed={filter === option}
              className="filter-button"
              key={option}
              onClick={() => setFilter(option)}
              type="button"
            >
              {option === "all" ? "All" : option === "positive" ? "Positive signals" : labelFor(option)}
            </button>
          ))}
        </div>
      </div>
      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        {ordered.length ? ordered.map((item) => (
          <article className="panel" key={`${item.code}-${item.related_paths.join("|")}`}>
            <div className="flex flex-wrap gap-2 text-xs font-semibold">
              <span className="badge">{labelFor(item.severity)}</span>
              <span className="badge">{labelFor(item.category)}</span>
            </div>
            <h3 className="mt-4 font-semibold text-white">{item.title}</h3>
            <p className="mt-2 text-sm leading-6 text-slate-300">{item.message}</p>
            <p className="mt-3 text-sm leading-6 text-indigo-200">{item.recommendation}</p>
            {item.evidence.length ? (
              <dl className="mt-4 flex flex-wrap gap-2 text-xs">
                {item.evidence.map((evidence) => (
                  <div className="rounded-lg bg-slate-950 px-2.5 py-1.5" key={`${evidence.kind}-${evidence.value}`}>
                    <dt className="inline text-slate-500">{codeLabel(evidence.kind)}: </dt>
                    <dd className="inline text-slate-200">{evidence.value}</dd>
                  </div>
                ))}
              </dl>
            ) : null}
            {item.related_paths.length ? (
              <div className="mt-4 flex flex-wrap gap-2">
                {item.related_paths.map((path) => <code className="path-chip" key={path}>{path}</code>)}
              </div>
            ) : null}
          </article>
        )) : <p className="panel text-sm text-slate-400">No findings match this filter.</p>}
      </div>
    </section>
  );
}
