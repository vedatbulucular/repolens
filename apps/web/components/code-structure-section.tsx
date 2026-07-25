import type { AnalysisResult } from "@/lib/api/contracts";

export function CodeStructureSection({ structure }: { structure: NonNullable<AnalysisResult["code_structure"]> }) {
  const denseFiles = [...structure.files].sort((a, b) => b.symbol_count - a.symbol_count || a.relative_path.localeCompare(b.relative_path)).slice(0, 50);
  return (
    <section aria-labelledby="structure-title">
      <h2 className="section-title" id="structure-title">Code structure</h2>
      <div className="mt-4 grid gap-5 lg:grid-cols-2">
        <article className="panel">
          <h3 className="font-semibold text-white">Symbol-dense files</h3>
          <div className="mt-4 max-h-96 space-y-2 overflow-auto">
            {denseFiles.length ? denseFiles.map((file) => (
              <div className="flex min-w-0 justify-between gap-4 rounded-lg bg-slate-950/70 px-3 py-2 text-sm" key={file.relative_path}>
                <code className="min-w-0 truncate text-slate-300" title={file.relative_path}>{file.relative_path}</code>
                <span className="shrink-0 text-slate-500">{file.symbol_count} symbols · {file.import_count} imports</span>
              </div>
            )) : <p className="text-sm text-slate-400">No supported source files detected.</p>}
          </div>
        </article>
        <article className="panel">
          <h3 className="font-semibold text-white">Declarations</h3>
          <div className="mt-4 max-h-96 space-y-2 overflow-auto">
            {structure.symbols.slice(0, 100).map((symbol) => (
              <div className="rounded-lg bg-slate-950/70 px-3 py-2" key={`${symbol.relative_path}-${symbol.qualified_name}`}>
                <p className="truncate text-sm text-slate-200" title={symbol.qualified_name}>{symbol.qualified_name}</p>
                <p className="mt-1 truncate text-xs text-slate-500" title={symbol.relative_path}>{symbol.kind} · {symbol.relative_path}</p>
              </div>
            ))}
            {!structure.symbols.length ? <p className="text-sm text-slate-400">No declarations extracted.</p> : null}
          </div>
          {structure.symbols.length > 100 ? <p className="mt-3 text-xs text-slate-500">Showing the first 100 of {structure.symbols.length} declarations.</p> : null}
        </article>
      </div>
    </section>
  );
}
