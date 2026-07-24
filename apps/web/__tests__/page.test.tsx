import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import Home from "../app/page";
import { createAnalysis } from "../lib/api/client";
import type { Analysis } from "../lib/api/contracts";

const push = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));
vi.mock("../lib/api/client", () => ({ createAnalysis: vi.fn() }));

describe("repository analysis form", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("has an accessible URL field and rejects invalid URLs", () => {
    render(<Home />);
    const input = screen.getByLabelText("GitHub repository URL");
    expect(input).toHaveAttribute("placeholder", "https://github.com/owner/repository");

    fireEvent.change(input, { target: { value: "http://github.com/owner/repository" } });
    fireEvent.submit(input.closest("form")!);

    expect(screen.getByRole("alert")).toHaveTextContent("Use https://github.com");
    expect(createAnalysis).not.toHaveBeenCalled();
  });

  it("submits once and navigates to the analysis route", async () => {
    let resolveRequest: (value: Analysis | PromiseLike<Analysis>) => void = () => undefined;
    vi.mocked(createAnalysis).mockReturnValue(
      new Promise((resolve) => {
        resolveRequest = resolve;
      }) as ReturnType<typeof createAnalysis>,
    );
    render(<Home />);
    const input = screen.getByLabelText("GitHub repository URL");
    fireEvent.change(input, { target: { value: "https://github.com/openai/openai-python" } });
    const button = screen.getByRole("button", { name: "Analyze repository" });
    fireEvent.click(button);
    fireEvent.click(button);

    expect(button).toBeDisabled();
    expect(createAnalysis).toHaveBeenCalledTimes(1);
    resolveRequest({
      id: "analysis-1",
      status: "queued",
      requested_at: "2026-07-24T12:00:00Z",
      started_at: null,
      completed_at: null,
      error_message: null,
      error_code: null,
      repository: {
        id: "repository-1",
        canonical_url: "https://github.com/openai/openai-python",
        owner: "openai",
        name: "openai-python",
        default_branch: null,
      },
    });
    await waitFor(() => expect(push).toHaveBeenCalledWith("/analysis/analysis-1"));
  });
});
