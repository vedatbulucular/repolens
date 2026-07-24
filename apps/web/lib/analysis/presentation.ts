const labels = {
  documentation: "Documentation",
  testing: "Testing",
  maintainability: "Maintainability",
  automation: "Automation",
  onboarding: "Onboarding",
  project_governance: "Project governance",
  excellent: "Excellent",
  good: "Good",
  fair: "Fair",
  needs_attention: "Needs attention",
  poor: "Poor",
  high: "High",
  medium: "Medium",
  low: "Low",
  info: "Info",
  queued: "Queued",
  processing: "Processing",
  completed: "Completed",
  failed: "Failed",
} satisfies Record<string, string>;

export const labelFor = (value: string): string =>
  labels[value as keyof typeof labels] ?? "Unknown";

export const codeLabel = (value: string): string =>
  /^[a-z0-9_]+$/.test(value)
    ? value
        .split("_")
        .map((word) => word[0]?.toUpperCase() + word.slice(1))
        .join(" ")
    : "Unknown";

export const formatBytes = (bytes: number): string => {
  if (!Number.isFinite(bytes) || bytes < 0) return "Unknown";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 ** 2) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 ** 2).toFixed(1)} MB`;
};
