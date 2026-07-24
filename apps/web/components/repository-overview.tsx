import { codeLabel, formatBytes } from "@/lib/analysis/presentation";
import type { AnalysisResult } from "@/lib/api/contracts";

export function RepositoryOverview({ result }: { result: AnalysisResult }) {
  const structure = result.code_structure?.summary;
  const metrics = [
    ["Files", result.repository_summary.regular_file_count],
    ["Directories", result.repository_summary.analyzed_directory_count],
    ["Analyzed size", formatBytes(result.repository_summary.total_file_bytes)],
    ["Supported source", structure?.supported_source_file_count ?? "Unavailable"],
    ["Parsed source", structure?.parsed_file_count ?? "Unavailable"],
    ["Symbols", structure?.total_symbol_count ?? "Unavailable"],
    ["Functions", structure?.total_function_count ?? "Unavailable"],
    ["Classes", structure?.total_class_count ?? "Unavailable"],
    ["Methods", structure?.total_method_count ?? "Unavailable"],
    ["Imports", structure?.total_import_count ?? "Unavailable"],
  ] as const;

  return (
    <section aria-labelledby="overview-title">
      <h2 className="section-title" id="overview-title">Repository overview</h2>
      <dl className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        {metrics.map(([label, value]) => (
          <div className="metric" key={label}><dt>{label}</dt><dd>{value}</dd></div>
        ))}
      </dl>

      <div className="mt-6 grid gap-5 lg:grid-cols-2">
        <article className="panel">
          <h3 className="font-semibold text-white">Languages</h3>
          <div className="mt-4 space-y-4">
            {result.languages.length ? result.languages.map((language) => (
              <div key={language.name}>
                <div className="flex justify-between gap-4 text-sm">
                  <span className="text-slate-200">{language.name}</span>
                  <span className="text-slate-400">{language.percentage.toFixed(1)}% · {language.file_count} files</span>
                </div>
                <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-slate-800">
                  <span className="block h-full bg-cyan-400" style={{ width: `${Math.min(100, Math.max(0, language.percentage))}%` }} />
                </div>
              </div>
            )) : <p className="text-sm text-slate-400">No programming languages detected.</p>}
          </div>
        </article>

        <article className="panel">
          <h3 className="font-semibold text-white">Technologies</h3>
          <div className="mt-4 space-y-3">
            {result.technologies.length ? result.technologies.map((technology) => (
              <div className="rounded-xl bg-slate-950/70 p-3" key={`${technology.category}-${technology.name}`}>
                <p className="font-medium text-slate-100">{technology.name}</p>
                <p className="mt-1 text-xs text-slate-500">{codeLabel(technology.category)} · {labelForConfidence(technology.confidence)}</p>
                <div className="mt-2 flex flex-wrap gap-2">
                  {technology.evidence.map((evidence) => <code className="path-chip" key={`${evidence.evidence_type}-${evidence.relative_path}`}>{evidence.relative_path}</code>)}
                </div>
              </div>
            )) : <p className="text-sm text-slate-400">No technologies detected.</p>}
          </div>
        </article>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <PathGroups result={result} />
        <EntryPoints result={result} />
      </div>
    </section>
  );
}

const labelForConfidence = (value: string) => value === "high" ? "High confidence" : value === "medium" ? "Medium confidence" : "Unknown confidence";

function PathGroups({ result }: { result: AnalysisResult }) {
  return (
    <article className="panel">
      <h3 className="font-semibold text-white">Important files</h3>
      <div className="mt-4 space-y-4">
        {result.important_files.length ? result.important_files.map((group) => (
          <div key={group.kind}>
            <p className="text-sm font-medium text-slate-300">{codeLabel(group.kind)} ({group.count})</p>
            <div className="mt-2 flex flex-wrap gap-2">{group.paths.map((path) => <code className="path-chip" key={path}>{path}</code>)}</div>
          </div>
        )) : <p className="text-sm text-slate-400">No important files detected.</p>}
      </div>
    </article>
  );
}

function EntryPoints({ result }: { result: AnalysisResult }) {
  return (
    <article className="panel">
      <h3 className="font-semibold text-white">Entry points</h3>
      <div className="mt-4 space-y-3">
        {result.entry_points.length ? result.entry_points.map((entry) => (
          <div className="rounded-xl bg-slate-950/70 p-3" key={`${entry.kind}-${entry.relative_path}`}>
            <code className="text-sm text-indigo-200">{entry.relative_path}</code>
            <p className="mt-1 text-xs text-slate-500">{codeLabel(entry.kind)} · {labelForConfidence(entry.confidence)}</p>
          </div>
        )) : <p className="text-sm text-slate-400">No entry points detected.</p>}
      </div>
    </article>
  );
}
