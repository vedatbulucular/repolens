import { ApiError } from "../api/errors";
import type { Analysis } from "../api/contracts";
import { getAnalysis } from "../api/client";

export const POLL_INTERVAL_MS = 2_000;
export const HIDDEN_POLL_INTERVAL_MS = 10_000;
export const MAX_POLL_DURATION_MS = 300_000;

type PollOptions = {
  signal: AbortSignal;
  onUpdate: (analysis: Analysis) => void;
  now?: () => number;
  wait?: (duration: number, signal: AbortSignal) => Promise<void>;
};

const waitFor = (duration: number, signal: AbortSignal): Promise<void> =>
  new Promise((resolve, reject) => {
    const timeout = window.setTimeout(resolve, duration);
    signal.addEventListener(
      "abort",
      () => {
        window.clearTimeout(timeout);
        reject(new DOMException("Aborted", "AbortError"));
      },
      { once: true },
    );
  });

export const pollAnalysis = async (
  id: string,
  { signal, onUpdate, now = Date.now, wait = waitFor }: PollOptions,
): Promise<Analysis> => {
  const started = now();
  while (!signal.aborted) {
    const analysis = await getAnalysis(id, signal);
    onUpdate(analysis);
    if (analysis.status === "completed" || analysis.status === "failed") return analysis;
    if (now() - started >= MAX_POLL_DURATION_MS) throw new ApiError("timeout");
    const delay = document.visibilityState === "hidden"
      ? HIDDEN_POLL_INTERVAL_MS
      : POLL_INTERVAL_MS;
    await wait(delay, signal);
  }
  throw new DOMException("Aborted", "AbortError");
};
