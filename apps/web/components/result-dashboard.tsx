import Link from "next/link";

import type { AnalysisResult } from "@/lib/api/contracts";
import { CategoryScoreGrid } from "./category-score-grid";
import { CodeStructureSection } from "./code-structure-section";
import { FindingsSection } from "./findings-section";
import { HealthScoreCard } from "./health-score-card";
import { RepositoryOverview } from "./repository-overview";
import { WarningList } from "./warning-list";

export function ResultDashboard({ result }: { result: AnalysisResult }) {
  const legacy = result.result_schema_version < 4 || !result.health_score;
  return (
    <main className="mx-auto max-w-7xl space-y-12 px-5 py-10 sm:px-8">
      <header className="flex flex-col justify-between gap-5 sm:flex-row sm:items-end">
        <div>
          <p className="text-sm font-medium text-emerald-300">Analysis completed</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-white sm:text-4xl">
            {result.repository.owner}/{result.repository.name}
          </h1>
          <a className="mt-2 inline-block text-sm text-slate-400 underline-offset-4 hover:text-white hover:underline" href={result.repository.canonical_url} rel="noreferrer noopener" target="_blank">
            View verified GitHub repository
          </a>
        </div>
        <Link className="button-secondary" href="/">Analyze another repository</Link>
      </header>

      {legacy ? (
        <p className="rounded-2xl border border-amber-400/30 bg-amber-400/10 p-4 text-sm text-amber-100" role="status">
          This result was produced by an older analysis version. Newer score sections may be unavailable.
        </p>
      ) : null}
      {result.health_score ? <HealthScoreCard health={result.health_score} /> : null}

      {result.health_score ? <CategoryScoreGrid scores={result.health_score.category_scores} /> : null}
      {result.quality_findings ? <FindingsSection findings={result.quality_findings.findings} /> : null}
      <RepositoryOverview result={result} />
      {result.code_structure ? <CodeStructureSection structure={result.code_structure} /> : null}
      <WarningList groups={[
        { label: "Inventory", warnings: result.warnings },
        { label: "Source structure", warnings: result.code_structure?.warnings ?? [] },
        { label: "Quality findings", warnings: result.quality_findings?.warnings ?? [] },
        { label: "Scoring", warnings: result.health_score?.warnings ?? [] },
      ]} />
    </main>
  );
}
