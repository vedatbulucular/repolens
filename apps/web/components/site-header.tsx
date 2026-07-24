import Link from "next/link";

export function SiteHeader() {
  return (
    <header className="border-b border-white/10 bg-slate-950/80 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 sm:px-8">
        <Link className="flex items-center gap-3 font-semibold tracking-tight text-white" href="/">
          <span
            aria-hidden="true"
            className="grid size-9 place-items-center rounded-xl bg-indigo-500 text-sm"
          >
            RL
          </span>
          RepoLens
        </Link>
        <span className="rounded-full border border-indigo-400/30 bg-indigo-400/10 px-3 py-1 text-xs font-medium text-indigo-200">
          Deterministic repository analysis
        </span>
      </div>
    </header>
  );
}
