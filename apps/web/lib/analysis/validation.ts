export const validateRepositoryUrl = (value: string): string | null => {
  if (!value.trim()) return "Enter a GitHub repository URL.";
  try {
    const url = new URL(value.trim());
    const segments = url.pathname.split("/").filter(Boolean);
    if (
      url.protocol !== "https:" ||
      url.hostname.toLowerCase() !== "github.com" ||
      url.port ||
      url.username ||
      url.password ||
      url.search ||
      url.hash ||
      segments.length !== 2 ||
      !segments.every((segment) => /^[A-Za-z0-9_.-]+$/.test(segment))
    ) {
      return "Use https://github.com/owner/repository without credentials, query, or fragment.";
    }
    return null;
  } catch {
    return "Enter a valid GitHub repository URL.";
  }
};
