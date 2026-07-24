import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { getAnalysis } from "../lib/api/client";
import {
  HIDDEN_POLL_INTERVAL_MS,
  MAX_POLL_DURATION_MS,
  pollAnalysis,
} from "../lib/analysis/polling";

vi.mock("../lib/api/client", () => ({ getAnalysis: vi.fn() }));

const state = (status: "queued" | "processing" | "completed" | "failed") => ({
  id: "analysis-1",
  status,
  requested_at: "2026-07-24T12:00:00Z",
  started_at: null,
  completed_at: null,
  error_message: null,
  error_code: null,
  repository: {
    id: "repository-1",
    canonical_url: "https://github.com/owner/repository",
    owner: "owner",
    name: "repository",
    default_branch: null,
  },
});

describe("analysis polling", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("runs one request at a time and stops after completion", async () => {
    vi.mocked(getAnalysis)
      .mockResolvedValueOnce(state("queued"))
      .mockResolvedValueOnce(state("processing"))
      .mockResolvedValueOnce(state("completed"));
    const updates = vi.fn();
    const result = await pollAnalysis("analysis-1", {
      signal: new AbortController().signal,
      onUpdate: updates,
      wait: async () => undefined,
    });

    expect(result.status).toBe("completed");
    expect(getAnalysis).toHaveBeenCalledTimes(3);
    expect(updates).toHaveBeenCalledTimes(3);
  });

  it("stops after failed and aborts safely", async () => {
    vi.mocked(getAnalysis).mockResolvedValueOnce(state("failed"));
    const failed = await pollAnalysis("analysis-1", {
      signal: new AbortController().signal,
      onUpdate: vi.fn(),
      wait: async () => undefined,
    });
    expect(failed.status).toBe("failed");

    const controller = new AbortController();
    controller.abort();
    await expect(
      pollAnalysis("analysis-1", {
        signal: controller.signal,
        onUpdate: vi.fn(),
        wait: async () => undefined,
      }),
    ).rejects.toMatchObject({ name: "AbortError" });
  });

  it("times out without cancelling the backend analysis", async () => {
    vi.mocked(getAnalysis).mockResolvedValueOnce(state("processing"));
    const now = vi.fn()
      .mockReturnValueOnce(0)
      .mockReturnValueOnce(MAX_POLL_DURATION_MS);
    const wait = vi.fn();

    await expect(
      pollAnalysis("analysis-1", {
        signal: new AbortController().signal,
        onUpdate: vi.fn(),
        now,
        wait,
      }),
    ).rejects.toMatchObject({ kind: "timeout" });

    expect(getAnalysis).toHaveBeenCalledTimes(1);
    expect(wait).not.toHaveBeenCalled();
  });

  it("slows polling while the document is hidden", async () => {
    vi.spyOn(document, "visibilityState", "get").mockReturnValue("hidden");
    vi.mocked(getAnalysis)
      .mockResolvedValueOnce(state("queued"))
      .mockResolvedValueOnce(state("completed"));
    const wait = vi.fn().mockResolvedValue(undefined);

    await pollAnalysis("analysis-1", {
      signal: new AbortController().signal,
      onUpdate: vi.fn(),
      wait,
    });

    expect(wait).toHaveBeenCalledOnce();
    expect(wait).toHaveBeenCalledWith(HIDDEN_POLL_INTERVAL_MS, expect.any(AbortSignal));
  });
});
