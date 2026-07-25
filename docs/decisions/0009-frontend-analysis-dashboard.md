# ADR 0009: Frontend analysis dashboard

- **Status:** Accepted
- **Date:** 2026-07-24

## Context

RepoLens already exposes typed analysis lifecycle and schema version 1–4 result endpoints. Stage 7 needs a public, anonymous browser workflow without weakening backend validation, persisting repository results in the browser, adding real-time infrastructure, or introducing a large UI dependency surface.

## Decision

The dashboard remains in the existing Next.js App Router application. The home route owns URL submission and `/analysis/[analysisId]` owns lifecycle polling and result presentation. Components are split by responsibility: form, progress/error state, health score, category scores, findings, repository overview, code structure, and warnings.

A single typed API client owns base-URL normalization, endpoint construction, fetch behavior, problem parsing, and runtime response validation. `NEXT_PUBLIC_API_BASE_URL` is validated as HTTP(S) and normalized without a trailing slash. The browser validates GitHub URLs only for immediate feedback; FastAPI remains authoritative. The API permits one configured frontend CORS origin and only GET, POST, and Content-Type.

Polling uses ordinary HTTP because analysis lifecycle endpoints already exist, traffic is low, terminal states are immutable, and WebSocket/SSE infrastructure would add operational complexity without an MVP requirement. Polling runs approximately every two seconds, slows to ten seconds in hidden tabs, has one active request, uses `AbortController`, stops on completed/failed, and stops the UI after five minutes without cancelling backend work. Manual retry creates a new bounded polling attempt. Result visibility races receive three bounded retries.

Backend contracts and UI presentation models are separate. Category, severity, status, band, and confidence labels are centralized. Unknown values become `Unknown`; raw payloads and internal details are never logged. Versions 1–3 render available sections with a fixed legacy notice. Malformed or unknown responses produce a generic safe error.

Result rendering is bounded to 50 source files and 100 symbols in the initial DOM. Paths and backend fixed text use normal React text output; `dangerouslySetInnerHTML`, source snippets, CI commands, and repository content are prohibited. External links are created only from runtime-validated canonical HTTPS GitHub URLs with `noopener noreferrer`.

The design uses responsive CSS/Tailwind grids, semantic headings, labels, status/alert live regions, visible focus, ARIA progress values, text labels in addition to color, and reduced-motion support. No chart, icon, or general-purpose UI library is added; native elements and simple CSS bars are sufficient and keep the bundle and maintenance surface small.

Vitest and Testing Library cover URL validation, API parsing, polling, errors, dashboard sections, filters, legacy results, and accessibility contracts. Playwright uses mocked API routes for reliable desktop/mobile lifecycle tests; the separate Docker smoke retains the real public-repository integration check.

## Consequences

- The frontend can evolve independently from deterministic analysis and scoring rules.
- HTTP polling is intentionally less immediate than server push but simpler to operate and test.
- Browser runtime validation duplicates selected API shape checks to fail closed on malformed data.
- Deployment must configure the public API URL and matching allowed frontend origin.
- Authentication, analysis history, shared result links, exports, deployment-specific routing, and user accounts require later decisions.

Stage 8 keeps this frontend contract unchanged while packaging it as a standalone non-root
production image and adding browser CI. Production origin, migration, readiness, and container
decisions are recorded in [ADR 0010](0010-production-readiness.md).
