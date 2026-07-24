import { expect, test } from "@playwright/test";

const repository = {
  id: "a91adcad-62ba-4036-a751-06a6110e95db",
  canonical_url: "https://github.com/owner/repository",
  owner: "owner",
  name: "repository",
  default_branch: "main",
};

const analysis = {
  id: "6de70949-7270-41dd-ae2d-45f71425006f",
  status: "completed",
  requested_at: "2026-07-24T12:00:00Z",
  started_at: "2026-07-24T12:00:01Z",
  completed_at: "2026-07-24T12:00:02Z",
  error_message: null,
  error_code: null,
  repository,
};

const categories = [
  ["documentation", 20],
  ["testing", 20],
  ["maintainability", 20],
  ["automation", 15],
  ["onboarding", 15],
  ["project_governance", 10],
].map(([category, weight]) => ({
  category,
  score: 90,
  weight,
  weighted_contribution: 18,
  penalty_total: 10,
  improvement_finding_count: 1,
  positive_signal_count: 0,
  applied_rules: [],
  summary_code: "limited_penalties",
}));

const result = {
  analysis_id: analysis.id,
  result_schema_version: 4,
  repository,
  repository_summary: {
    regular_file_count: 8,
    analyzed_directory_count: 3,
    total_file_bytes: 4096,
  },
  languages: [{ name: "Python", file_count: 5, total_bytes: 3000, percentage: 73.2 }],
  important_files: [{ kind: "readme", count: 1, paths: ["README.md"], truncated: false }],
  technologies: [{ name: "FastAPI", category: "framework", confidence: "high", evidence: [{ evidence_type: "manifest", relative_path: "pyproject.toml" }] }],
  entry_points: [{ kind: "python_module", relative_path: "src/main.py", confidence: "high", evidence_type: "source_file" }],
  warnings: [],
  code_structure: {
    summary: {
      supported_source_file_count: 5,
      parsed_file_count: 5,
      parse_error_file_count: 0,
      total_symbol_count: 8,
      total_function_count: 4,
      total_class_count: 1,
      total_method_count: 2,
      total_import_count: 7,
    },
    files: [{ relative_path: "src/main.py", language: "Python", symbol_count: 4, import_count: 2, class_count: 1, function_count: 2, method_count: 1, parse_status: "parsed" }],
    symbols: [{ relative_path: "src/main.py", kind: "function", name: "create_app", qualified_name: "create_app" }],
    imports: [],
    warnings: [],
  },
  quality_findings: {
    summary: { positive_signal_count: 0, improvement_finding_count: 1 },
    findings: [{ code: "tests_missing", category: "testing", severity: "high", title: "Tests are missing", message: "No test files were detected.", recommendation: "Add tests.", evidence: [], related_paths: [] }],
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
  requested_at: analysis.requested_at,
  started_at: analysis.started_at,
  completed_at: analysis.completed_at,
};

test.beforeEach(async ({ page }) => {
  let statusRequestCount = 0;
  await page.route("http://localhost:8000/api/v1/analyses", async (route) => {
    await route.fulfill({ status: 202, contentType: "application/json", body: JSON.stringify({ ...analysis, status: "queued" }) });
  });
  await page.route(`http://localhost:8000/api/v1/analyses/${analysis.id}`, async (route) => {
    statusRequestCount += 1;
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        ...analysis,
        status: statusRequestCount === 1 ? "processing" : "completed",
      }),
    });
  });
  await page.route(`http://localhost:8000/api/v1/analyses/${analysis.id}/result`, async (route) => {
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(result) });
  });
});

test("submits a repository and renders the completed dashboard", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("GitHub repository URL").fill("https://github.com/owner/repository");
  await page.getByRole("button", { name: "Analyze repository" }).click();

  await expect(page).toHaveURL(`/analysis/${analysis.id}`);
  await expect(page.getByLabel("Repository health score: 90 out of 100")).toBeVisible();
  await expect(page.getByRole("progressbar")).toHaveCount(6);
  await expect(page.getByText("Tests are missing")).toBeVisible();
  await expect(page.getByText("Code structure")).toBeVisible();
});

test("shows validation feedback without making an API request", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("GitHub repository URL").fill("http://github.com/owner/repository");
  await page.getByRole("button", { name: "Analyze repository" }).click();

  await expect(page.locator("#repository-error")).toContainText("Use https://github.com");
  await expect(page).toHaveURL("/");
});

test("shows a safe failure state and allows a manual status retry", async ({ page }) => {
  let failedStatusRequests = 0;
  await page.route(`http://localhost:8000/api/v1/analyses/${analysis.id}`, async (route) => {
    failedStatusRequests += 1;
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        ...analysis,
        status: "failed",
        error_code: "analysis_failed",
      }),
    });
  });

  await page.goto(`/analysis/${analysis.id}`);

  await expect(page.locator('section[role="alert"]')).toContainText("Analysis unavailable");
  await expect(page.getByText("The repository analysis failed. You can start a new analysis.")).toBeVisible();
  await page.getByRole("button", { name: "Check again" }).click();
  await expect.poll(() => failedStatusRequests).toBe(2);
  await expect(page.locator('section[role="alert"]')).toContainText("Analysis unavailable");
});
