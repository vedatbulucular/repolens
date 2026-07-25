import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ResultDashboard } from "../components/result-dashboard";
import { AnalysisProgress } from "../components/analysis-progress";
import type { AnalysisResult } from "../lib/api/contracts";

const categories = [
  "documentation",
  "testing",
  "maintainability",
  "automation",
  "onboarding",
  "project_governance",
].map((category) => ({
  category,
  score: 90,
  weight: category === "project_governance" ? 10 : category === "automation" || category === "onboarding" ? 15 : 20,
  penalty_total: 10,
  improvement_finding_count: 1,
  positive_signal_count: 1,
}));

const result: AnalysisResult = {
  analysis_id: "analysis-1",
  result_schema_version: 4,
  repository: {
    id: "repository-1",
    canonical_url: "https://github.com/owner/repository",
    owner: "owner",
    name: "repository",
    default_branch: "main",
  },
  repository_summary: {
    regular_file_count: 12,
    analyzed_directory_count: 4,
    total_file_bytes: 2048,
  },
  languages: [{ name: "TypeScript", file_count: 8, total_bytes: 1800, percentage: 87.5 }],
  important_files: [{ kind: "readme", count: 1, paths: ["README.md"], truncated: false }],
  technologies: [],
  entry_points: [{ kind: "web_entry", relative_path: "app/page.tsx", confidence: "high", evidence_type: "file" }],
  warnings: [],
  code_structure: {
    summary: {
      supported_source_file_count: 8,
      parsed_file_count: 8,
      parse_error_file_count: 0,
      total_symbol_count: 12,
      total_function_count: 4,
      total_class_count: 1,
      total_method_count: 2,
      total_import_count: 8,
    },
    files: [{ relative_path: "app/page.tsx", language: "TypeScript", symbol_count: 4, import_count: 2, class_count: 0, function_count: 2, method_count: 0, parse_status: "parsed" }],
    symbols: [{ relative_path: "app/page.tsx", kind: "function", name: "Home", qualified_name: "Home" }],
    imports: [],
    warnings: [],
  },
  quality_findings: {
    summary: { positive_signal_count: 1, improvement_finding_count: 1 },
    findings: [
      { code: "tests_missing", category: "testing", severity: "high", title: "Tests are missing", message: "No test files were detected.", recommendation: "Add tests.", evidence: [], related_paths: [] },
      { code: "documentation_present", category: "documentation", severity: "info", title: "Documentation is present", message: "A README was detected.", recommendation: "Keep it current.", evidence: [{ kind: "file_count", value: 1 }], related_paths: ["README.md"] },
    ],
    warnings: [],
  },
  health_score: {
    overall_score: 90,
    health_band: "excellent",
    health_band_message: "Repository readiness signals are excellent within the analyzed scope.",
    confidence: "high",
    category_scores: categories,
    warnings: [],
  },
};

describe("result dashboard", () => {
  it("renders scores, six categories, overview, empty technologies, and accessible progress", () => {
    render(<ResultDashboard result={result} />);

    expect(screen.getByLabelText("Repository health score: 90 out of 100")).toBeInTheDocument();
    expect(screen.getByText("Excellent")).toBeInTheDocument();
    expect(screen.getAllByRole("progressbar")).toHaveLength(6);
    expect(screen.getByText("No technologies detected.")).toBeInTheDocument();
    expect(screen.getAllByText("12", { selector: "dd" }).length).toBeGreaterThan(0);
    expect(screen.getByText("No analysis warnings were reported.")).toBeInTheDocument();
    expect(screen.queryByText("PRIVATE_SOURCE_SNIPPET")).not.toBeInTheDocument();
  });

  it("filters improvements and positive signals without rendering HTML", () => {
    render(<ResultDashboard result={result} />);

    fireEvent.click(screen.getByRole("button", { name: "Positive signals" }));
    expect(screen.getByText("Documentation is present")).toBeInTheDocument();
    expect(screen.queryByText("Tests are missing")).not.toBeInTheDocument();
  });

  it("shows a safe legacy-schema message and unknown label fallback", () => {
    render(
      <ResultDashboard
        result={{
          ...result,
          result_schema_version: 3,
          health_score: null,
          quality_findings: null,
          code_structure: null,
          languages: [{ ...result.languages[0], name: "Unknown" }],
        }}
      />,
    );

    expect(screen.getByRole("status")).toHaveTextContent("older analysis version");
    expect(screen.queryByLabelText(/Repository health score/)).not.toBeInTheDocument();
  });

  it("keeps long paths bounded while preserving their accessible title", () => {
    const longPath = `src/${"nested/".repeat(40)}module.ts`;
    render(
      <ResultDashboard
        result={{
          ...result,
          code_structure: {
            ...result.code_structure!,
            files: [{ ...result.code_structure!.files[0], relative_path: longPath }],
          },
        }}
      />,
    );

    expect(screen.getByTitle(longPath)).toHaveClass("truncate");
  });

  it("explains that a long-running analysis can continue safely", () => {
    render(<AnalysisProgress analysis={null} elapsedSeconds={60} />);

    expect(screen.getByRole("status")).toHaveTextContent("can take several minutes");
  });
});
