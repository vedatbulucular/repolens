"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useRef, useState } from "react";

import { createAnalysis } from "@/lib/api/client";
import { ApiError } from "@/lib/api/errors";
import { validateRepositoryUrl } from "@/lib/analysis/validation";

export function AnalysisForm() {
  const router = useRouter();
  const submitting = useRef(false);
  const [repositoryUrl, setRepositoryUrl] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (submitting.current) return;
    const validationError = validateRepositoryUrl(repositoryUrl);
    if (validationError) {
      setError(validationError);
      return;
    }
    submitting.current = true;
    setPending(true);
    setError(null);
    try {
      const analysis = await createAnalysis(repositoryUrl.trim());
      router.push(`/analysis/${encodeURIComponent(analysis.id)}`);
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught.message
          : "The analysis could not be started. Please try again.",
      );
    } finally {
      submitting.current = false;
      setPending(false);
    }
  };

  return (
    <form
      aria-labelledby="repository-form-title"
      className="mt-10 rounded-3xl border border-white/10 bg-white/6 p-5 shadow-2xl shadow-indigo-950/30 sm:p-7"
      onSubmit={submit}
    >
      <h2 className="text-lg font-semibold text-white" id="repository-form-title">
        Analyze a public repository
      </h2>
      <p className="mt-1 text-sm leading-6 text-slate-400">
        RepoLens inspects repository metadata as untrusted data. It never runs repository code.
      </p>
      <div className="mt-5 flex flex-col gap-3 sm:flex-row">
        <div className="flex-1">
          <label className="mb-2 block text-sm font-medium text-slate-200" htmlFor="repository-url">
            GitHub repository URL
          </label>
          <input
            aria-describedby={error ? "repository-error" : "repository-help"}
            autoComplete="url"
            className="h-12 w-full rounded-xl border border-slate-700 bg-slate-950/70 px-4 text-sm text-white outline-none transition placeholder:text-slate-500 focus:border-indigo-400 focus:ring-4 focus:ring-indigo-500/20"
            id="repository-url"
            name="repositoryUrl"
            onChange={(event) => {
              setRepositoryUrl(event.target.value);
              if (error) setError(null);
            }}
            placeholder="https://github.com/owner/repository"
            type="url"
            value={repositoryUrl}
          />
          <p className="mt-2 text-xs text-slate-500" id="repository-help">
            Public github.com repositories only.
          </p>
        </div>
        <button
          className="mt-0 h-12 self-start rounded-xl bg-indigo-500 px-6 text-sm font-semibold text-white transition hover:bg-indigo-400 disabled:cursor-not-allowed disabled:opacity-60 sm:mt-7"
          disabled={pending}
          type="submit"
        >
          {pending ? "Starting analysis…" : "Analyze repository"}
        </button>
      </div>
      {error ? (
        <p className="mt-4 rounded-xl border border-rose-400/30 bg-rose-400/10 px-4 py-3 text-sm text-rose-200" id="repository-error" role="alert">
          {error}
        </p>
      ) : null}
    </form>
  );
}
