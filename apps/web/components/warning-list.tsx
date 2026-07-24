import { codeLabel } from "@/lib/analysis/presentation";
import type { SafeWarning } from "@/lib/api/contracts";

export function WarningList({ groups }: { groups: Array<{ label: string; warnings: SafeWarning[] }> }) {
  const count = groups.reduce((total, group) => total + group.warnings.length, 0);
  return (
    <section aria-labelledby="warnings-title">
      <h2 className="section-title" id="warnings-title">Analysis warnings</h2>
      {!count ? <p className="panel mt-4 text-sm text-emerald-200">No analysis warnings were reported.</p> : (
        <div className="mt-4 grid gap-4 lg:grid-cols-2">
          {groups.filter((group) => group.warnings.length).map((group) => (
            <article className="panel" key={group.label}>
              <h3 className="font-semibold text-white">{group.label}</h3>
              <ul className="mt-3 space-y-3">
                {group.warnings.map((warning, index) => (
                  <li className="rounded-xl border border-amber-400/20 bg-amber-400/5 p-3 text-sm" key={`${warning.code}-${warning.relative_path ?? index}`}>
                    <p className="font-medium text-amber-200">{codeLabel(warning.code)}</p>
                    <p className="mt-1 leading-6 text-slate-300">{warning.message}</p>
                    {warning.relative_path ? <code className="path-chip mt-2 inline-block">{warning.relative_path}</code> : null}
                  </li>
                ))}
              </ul>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
