import { AnalysisForm } from "@/components/analysis-form";
import { SiteHeader } from "@/components/site-header";

export default function Home() {
  return (
    <div className="min-h-screen bg-slate-950 text-white">
      <SiteHeader />
      <main className="relative mx-auto max-w-5xl overflow-hidden px-5 pb-20 pt-16 sm:px-8 sm:pt-24">
        <div aria-hidden="true" className="pointer-events-none absolute left-1/2 top-0 -z-0 size-[36rem] -translate-x-1/2 rounded-full bg-indigo-600/15 blur-3xl" />
        <p className="relative text-sm font-semibold uppercase tracking-[0.22em] text-indigo-300">
          Repository onboarding, clarified
        </p>
        <h1 className="relative mt-5 max-w-4xl text-4xl font-semibold tracking-[-0.04em] sm:text-6xl sm:leading-[1.08]">
          Understand a repository before your first commit.
        </h1>
        <p className="relative mt-6 max-w-2xl text-base leading-7 text-slate-300 sm:text-lg">
          Analyze a public GitHub repository to see its structure, technologies, quality findings, and explainable health score.
        </p>
        <div className="relative"><AnalysisForm /></div>
      </main>
      <footer className="border-t border-white/10 px-6 py-5 text-center text-xs text-slate-500">
        RepoLens &middot; Built openly for faster developer onboarding.
      </footer>
    </div>
  );
}
