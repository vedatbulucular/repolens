import { ApiError } from "./errors";
import { parseAnalysis, parseResult, type Analysis, type AnalysisResult } from "./contracts";

export const normalizeApiBaseUrl = (value: string): string => {
  try {
    const url = new URL(value);
    if (!["http:", "https:"].includes(url.protocol) || url.username || url.password) {
      throw new Error("invalid");
    }
    return url.toString().replace(/\/+$/, "");
  } catch {
    throw new ApiError("unknown");
  }
};

export const API_BASE_URL = normalizeApiBaseUrl(
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000",
);

export const apiUrl = (path: string): string =>
  `${API_BASE_URL}/${path.replace(/^\/+/, "")}`;

const request = async <T>(
  path: string,
  parser: (value: unknown) => T,
  init: RequestInit,
): Promise<T> => {
  let response: Response;
  try {
    response = await fetch(apiUrl(path), init);
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") throw error;
    throw new ApiError("network");
  }

  let payload: unknown;
  try {
    payload = await response.json();
  } catch {
    throw new ApiError("invalid_response", response.status);
  }

  if (!response.ok) {
    const problem =
      typeof payload === "object" &&
      payload !== null &&
      typeof (payload as Record<string, unknown>).type === "string"
        ? ((payload as Record<string, unknown>).type as string)
        : undefined;
    throw new ApiError(
      response.status === 404 ? "not_found" : "backend_problem",
      response.status,
      problem,
    );
  }

  try {
    return parser(payload);
  } catch {
    throw new ApiError("invalid_response", response.status);
  }
};

export const createAnalysis = (repositoryUrl: string, signal?: AbortSignal): Promise<Analysis> =>
  request("/api/v1/analyses", parseAnalysis, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ repository_url: repositoryUrl }),
    signal,
  });

export const getAnalysis = (id: string, signal?: AbortSignal): Promise<Analysis> =>
  request(`/api/v1/analyses/${encodeURIComponent(id)}`, parseAnalysis, {
    method: "GET",
    signal,
  });

export const getAnalysisResult = (
  id: string,
  signal?: AbortSignal,
): Promise<AnalysisResult> =>
  request(`/api/v1/analyses/${encodeURIComponent(id)}/result`, parseResult, {
    method: "GET",
    signal,
  });
