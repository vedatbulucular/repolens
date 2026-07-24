import { afterEach, describe, expect, it, vi } from "vitest";

import {
  apiUrl,
  createAnalysis,
  getAnalysis,
  getAnalysisResult,
  normalizeApiBaseUrl,
} from "../lib/api/client";
import { ApiError } from "../lib/api/errors";

const analysis = {
  id: "6de70949-7270-41dd-ae2d-45f71425006f",
  status: "queued",
  requested_at: "2026-07-24T12:00:00Z",
  started_at: null,
  completed_at: null,
  error_message: null,
  error_code: null,
  repository: {
    id: "a91adcad-62ba-4036-a751-06a6110e95db",
    canonical_url: "https://github.com/owner/repository",
    owner: "owner",
    name: "repository",
    default_branch: null,
  },
};

describe("API client", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("normalizes paths and sends the exact POST payload", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(analysis), { status: 202, headers: { "Content-Type": "application/json" } }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await createAnalysis("https://github.com/owner/repository");

    expect(apiUrl("/api/v1/analyses")).toBe("http://localhost:8000/api/v1/analyses");
    expect(normalizeApiBaseUrl("https://api.example///")).toBe("https://api.example");
    expect(fetchMock).toHaveBeenCalledWith(
      "http://localhost:8000/api/v1/analyses",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ repository_url: "https://github.com/owner/repository" }),
      }),
    );
  });

  it("maps problem JSON, non-JSON, malformed, and network failures safely", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValueOnce(
      new Response(JSON.stringify({ type: "analysis_not_found" }), { status: 404 }),
    ));
    await expect(getAnalysis(analysis.id)).rejects.toMatchObject({ kind: "not_found" });

    vi.stubGlobal("fetch", vi.fn().mockResolvedValueOnce(new Response("not-json", { status: 500 })));
    await expect(getAnalysis(analysis.id)).rejects.toMatchObject({ kind: "invalid_response" });

    vi.stubGlobal("fetch", vi.fn().mockResolvedValueOnce(
      new Response(JSON.stringify({ status: "queued" }), { status: 200 }),
    ));
    await expect(getAnalysis(analysis.id)).rejects.toMatchObject({ kind: "invalid_response" });

    vi.stubGlobal("fetch", vi.fn().mockRejectedValueOnce(new TypeError("private network detail")));
    await expect(getAnalysis(analysis.id)).rejects.toBeInstanceOf(ApiError);
  });

  it("parses status and legacy result responses from their exact endpoints", async () => {
    const legacyResult = {
      analysis_id: analysis.id,
      result_schema_version: 1,
      repository: analysis.repository,
      repository_summary: {
        regular_file_count: 1,
        analyzed_directory_count: 0,
        total_file_bytes: 13,
      },
      languages: [],
      important_files: [],
      technologies: [],
      entry_points: [],
      warnings: [],
      code_structure: null,
      quality_findings: null,
      health_score: null,
    };
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(
        new Response(JSON.stringify(analysis), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify(legacyResult), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      );
    vi.stubGlobal("fetch", fetchMock);

    await expect(getAnalysis(analysis.id)).resolves.toMatchObject({ status: "queued" });
    await expect(getAnalysisResult(analysis.id)).resolves.toMatchObject({
      result_schema_version: 1,
      health_score: null,
    });
    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      `http://localhost:8000/api/v1/analyses/${analysis.id}`,
      `http://localhost:8000/api/v1/analyses/${analysis.id}/result`,
    ]);
  });

  it("preserves abort errors without exposing them as network failures", async () => {
    const abortError = new DOMException("Aborted", "AbortError");
    vi.stubGlobal("fetch", vi.fn().mockRejectedValueOnce(abortError));

    await expect(getAnalysis(analysis.id, new AbortController().signal)).rejects.toBe(abortError);
  });
});
