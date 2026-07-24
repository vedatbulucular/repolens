"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { getAnalysisResult } from "@/lib/api/client";
import type { Analysis, AnalysisResult } from "@/lib/api/contracts";
import { ApiError } from "@/lib/api/errors";
import { pollAnalysis } from "@/lib/analysis/polling";
import { AnalysisProgress } from "./analysis-progress";
import { ResultDashboard } from "./result-dashboard";

const RESULT_RETRY_COUNT = 3;

const sleep = (duration: number, signal: AbortSignal) =>
  new Promise<void>((resolve, reject) => {
    const timeout = window.setTimeout(resolve, duration);
    signal.addEventListener("abort", () => {
      window.clearTimeout(timeout);
      reject(new DOMException("Aborted", "AbortError"));
    }, { once: true });
  });

async function loadResult(id: string, signal: AbortSignal): Promise<AnalysisResult> {
  for (let attempt = 0; attempt < RESULT_RETRY_COUNT; attempt += 1) {
    try {
      return await getAnalysisResult(id, signal);
    } catch (error) {
      if (
        error instanceof ApiError &&
        [404, 409].includes(error.status ?? 0) &&
        attempt < RESULT_RETRY_COUNT - 1
      ) {
        await sleep(750, signal);
        continue;
      }
      throw error;
    }
  }
  throw new ApiError("unknown");
}

export function AnalysisScreen({ analysisId }: { analysisId: string }) {
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [timedOut, setTimedOut] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [attempt, setAttempt] = useState(0);
  const active = useRef(false);

  useEffect(() => {
    const controller = new AbortController();
    const started = Date.now();
    const timer = window.setInterval(() => setElapsed(Math.floor((Date.now() - started) / 1000)), 1_000);
    if (active.current) return () => window.clearInterval(timer);
    active.current = true;
    setError(null);
    setTimedOut(false);

    void pollAnalysis(analysisId, {
      signal: controller.signal,
      onUpdate: setAnalysis,
    })
      .then(async (finalAnalysis) => {
        if (finalAnalysis.status === "failed") {
          throw new ApiError("backend_problem", 409, finalAnalysis.error_code ?? "analysis_failed");
        }
        return loadResult(analysisId, controller.signal);
      })
      .then(setResult)
      .catch((caught: unknown) => {
        if (caught instanceof DOMException && caught.name === "AbortError") return;
        if (caught instanceof ApiError && caught.kind === "timeout") setTimedOut(true);
        setError(caught instanceof ApiError ? caught.message : "The analysis could not be completed. Please try again.");
      })
      .finally(() => {
        active.current = false;
        window.clearInterval(timer);
      });

    return () => {
      controller.abort();
      active.current = false;
      window.clearInterval(timer);
    };
  }, [analysisId, attempt]);

  if (result) return <ResultDashboard result={result} />;

  return (
    <main className="mx-auto max-w-3xl px-5 py-12 sm:px-8">
      {error ? (
        <section className="rounded-3xl border border-rose-400/30 bg-rose-400/10 p-7 text-center" role="alert">
          <h1 className="text-2xl font-semibold text-white">
            {timedOut ? "Analysis is still running" : "Analysis unavailable"}
          </h1>
          <p className="mt-3 text-sm leading-6 text-rose-100">{error}</p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <button className="button-primary" onClick={() => setAttempt((value) => value + 1)} type="button">
              Check again
            </button>
            <Link className="button-secondary" href="/">Back to home</Link>
          </div>
        </section>
      ) : (
        <>
          <AnalysisProgress analysis={analysis} elapsedSeconds={elapsed} />
          <div className="mt-5 text-center">
            <Link className="text-sm text-slate-400 underline-offset-4 hover:text-white hover:underline" href="/">
              Back to home
            </Link>
          </div>
        </>
      )}
    </main>
  );
}
