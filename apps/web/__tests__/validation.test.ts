import { describe, expect, it } from "vitest";

import { validateRepositoryUrl } from "../lib/analysis/validation";

describe("repository URL validation", () => {
  it.each([
    "",
    "http://github.com/owner/repository",
    "https://gitlab.com/owner/repository",
    "https://user:pass@github.com/owner/repository",
    "https://github.com/owner/repository?tab=readme",
    "https://github.com/owner/repository#readme",
    "https://github.com/owner",
  ])("rejects %s", (value) => {
    expect(validateRepositoryUrl(value)).not.toBeNull();
  });

  it("accepts a canonical public GitHub URL", () => {
    expect(validateRepositoryUrl("https://github.com/owner/repository")).toBeNull();
  });
});
