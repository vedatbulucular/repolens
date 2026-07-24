export type ApiErrorKind =
  | "validation"
  | "network"
  | "timeout"
  | "backend_problem"
  | "not_found"
  | "invalid_response"
  | "unknown";

const SAFE_MESSAGES: Record<string, string> = {
  invalid_repository_url: "Enter a supported public GitHub repository URL.",
  analysis_not_found: "This analysis could not be found.",
  analysis_failed: "The repository analysis failed. You can start a new analysis.",
  analysis_queue_unavailable: "Analysis is temporarily unavailable. Please try again.",
  database_error: "The service is temporarily unavailable. Please try again.",
};

export class ApiError extends Error {
  constructor(
    public readonly kind: ApiErrorKind,
    public readonly status?: number,
    public readonly problemType?: string,
  ) {
    super(SAFE_MESSAGES[problemType ?? ""] ?? fallbackMessage(kind));
    this.name = "ApiError";
  }
}

export const fallbackMessage = (kind: ApiErrorKind): string => {
  if (kind === "network") return "The service could not be reached. Check your connection.";
  if (kind === "timeout") return "The analysis is taking longer than expected.";
  if (kind === "not_found") return SAFE_MESSAGES.analysis_not_found;
  if (kind === "validation") return SAFE_MESSAGES.invalid_repository_url;
  return "The analysis could not be completed. Please try again.";
};
