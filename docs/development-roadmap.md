# RepoLens development roadmap

## Delivery model

RepoLens is delivered in small, reviewable stages. A stage may begin only after the preceding stage meets its acceptance criteria and the next scope is explicitly approved. Future-stage structure should not be added early unless the active stage uses it.

The invariant across all stages is that RepoLens never executes code or scripts from an analyzed repository.

## Stage 0 — Architecture decisions and project foundation

**Status:** Complete

### Scope

- Create the `apps/web` Next.js, TypeScript, Tailwind CSS, pnpm application.
- Create the `apps/api` FastAPI, Python, uv application with `GET /health`.
- Add a non-functional landing page and baseline frontend test.
- Add typed API settings, OpenAPI metadata, and a health endpoint test.
- Configure ESLint, TypeScript, Vitest, Ruff, mypy, and pytest.
- Define web, API, PostgreSQL, and Redis development services in Docker Compose.
- Add push and pull-request CI for all quality checks and the web production build.
- Add repository, architecture, product, roadmap, contribution, agent, and license documentation.

### Explicit boundary

No repository analysis, acquisition, URL validation, persistence models, migrations, Celery jobs, Tree-sitter, authentication, AI integration, scoring, or real dashboard behavior.

### Acceptance criteria

- The web and API development servers start with the documented native commands.
- The four-service Compose definition is valid and the web and API are reachable.
- `GET /health` returns the documented typed payload.
- Backend format, lint, type-check, and test checks pass.
- Frontend lint, type-check, test, and production-build checks pass.
- CI runs the same checks for pushes and pull requests.
- Documentation accurately states that analysis is not implemented.

## Stage 1 — Analysis lifecycle

**Status:** Complete

### Scope

- Define the supported public GitHub URL policy and canonicalization rules.
- Add the first repository and analysis persistence models with migrations.
- Add endpoints to create an analysis and read its state.
- Introduce Redis and Celery with an initial idempotent analysis job.
- Define and test queued, processing, completed, and failed transitions.

### Acceptance criteria

- A valid supported URL creates or reuses a canonical repository identity and returns an analysis ID.
- Unsupported or malformed URLs return a documented validation error.
- The worker moves an analysis through valid states and records safe failures.
- Migrations create and roll back the first schema in a clean database.
- No repository is downloaded or analyzed yet.

## Stage 2 — Safe repository acquisition

**Status:** Complete

### Scope

- Acquire public repository snapshots using the approved shallow-clone or archive strategy.
- Create isolated temporary workspaces with guaranteed cleanup.
- Enforce repository-size, file-count, file-size, redirect, and timeout limits.
- Prevent symbolic-link and path traversal outside the workspace.
- Classify acquisition failures without leaking source or credentials.

Stage 2A uses a depth-one, single-branch Git clone and rejects all symbolic links. Stage 2B confines the worker with a read-only root filesystem, dropped capabilities, no-new-privileges, bounded writable tmpfs mounts, explicit memory/CPU/PID limits, isolated data and egress networks, loopback-only infrastructure ports, and bounded Redis redelivery visibility. The source tree is scanned only to enforce safety limits; inventory and technology detection remain in Stage 3.

### Acceptance criteria

- Only repositories allowed by the public GitHub policy are acquired.
- Limit violations end in a documented safe failure state.
- Tests prove cleanup after success, failure, cancellation, and timeout.
- No repository-provided command, hook, dependency, or executable runs.
- The Docker worker is non-root, capability-free, read-only outside its bounded tmpfs mounts, and resource-limited.
- Worker loss preserves idempotent redelivery, while normal shutdown gives active acquisition time to clean up.

## Stage 3 — File inventory and technology detection

**Status:** Stage 3A is complete through Stage 3A-2B2

### Scope

- Build a bounded file tree and metadata inventory.
- Detect languages from supported extensions and byte counts.
- Identify configuration, documentation, environment-example, CI, and test signals.
- Apply explicit directory, generated-content, binary, and oversized-file exclusions.
- Parse allowlisted manifest facts without retaining versions, commands, URLs, or source content.
- Detect bounded technology evidence and conservative entry points without ASTs.
- Serialize bounded inventory results explicitly, persist at most one versioned JSONB result per analysis, and expose lifecycle-aware typed result reads.

Stage 3A-2B2 connects these modules to the production worker. Inventory runs inside the validated acquisition context; workspace cleanup finishes before a short processing-token-owned transaction persists the single result and marks the analysis completed.

### Acceptance criteria

- Fixed repository fixtures produce exact expected file, language, and byte totals.
- Important documentation and configuration signals are reported with source paths.
- Excluded, binary, oversized, and unsafe paths are skipped consistently.
- Inventory work remains within configured resource limits.
- Worker redelivery is idempotent, cleanup precedes finalization, and a completed analysis has exactly one result.

## Stage 4 — Python, TypeScript, and JavaScript source parsing

**Status:** Complete

### Scope

- Parse Python with the standard-library AST and TypeScript/JavaScript with pinned, language-specific Tree-sitter grammars.
- Extract bounded functions, async functions, classes, methods, imports, reliable export signals, file counters, and repository summaries.
- Preserve inventory categories while excluding ignored, binary, sensitive, oversized, unreadable, and unsupported source.
- Isolate malformed files and parser failures with fixed warnings; fail safely on global limits, unsafe paths, or the total deadline.
- Persist new worker results as schema version 2 while continuing to read schema version 1.

### Acceptance criteria

- Known Python, TypeScript, JavaScript, JSX, and TSX fixtures produce deterministic symbols and imports.
- An invalid or unsupported source file does not fail the complete analysis when a bounded warning is sufficient.
- Parser time, file, symbol, import, imported-name, and warning limits are enforced and tested.
- Source bodies, snippets, literals, parser exceptions, tokens, and workspace paths never enter persisted results.
- Source analysis runs before workspace cleanup; cleanup still precedes atomic result persistence and completion.

## Stage 5 — Deterministic repository-quality findings

**Status:** Complete

### Scope

- Define stable immutable finding, category, severity, numeric-evidence, safe-path, summary, and warning contracts.
- Add deterministic documentation, testing, governance, automation, maintainability, and onboarding rules.
- Include positive signals and improvement findings without calculating category or overall scores.
- Read selected README and CI content only through bounded symlink-resistant UTF-8/UTF-8-BOM inspection and never persist that text.
- Persist schema version 3 results while continuing to read versions 1 and 2.
- Document thresholds, heuristic limitations, safety bounds, and future scoring inputs.

### Acceptance criteria

- Every finding has a stable code, fixed safe text, category, severity, recommendation, bounded numeric evidence, and safe relative paths.
- The same fixture produces exactly the same ordered findings and summary counters.
- README, CI, source, exception, token, secret, command, and workspace text cannot enter the result.
- Finding, related-path, evidence, document-read, result-size, and monotonic time limits are enforced and tested.
- Versions 1 and 2 remain readable; version 3 requires typed source structure and quality findings.
- Unit tests cover positive, negative, boundary, false-positive, truncation, unsafe-path, and worker failure cases.

## Stage 6 — Scoring, reporting, and API completion

**Status:** Health scoring complete; report exports remain future work.

### Scope

- Define immutable category weights, finding-code penalties, occurrence caps, half-up score calculation, and fixed health bands.
- Produce six category scores, a bounded weighted overall score, applied-rule explanations, and confidence/coverage without filesystem access.
- Persist schema version 4 results and expose a typed `health_score` through the existing completed-result endpoint.
- Continue reading schema versions 1 through 3 with fields introduced later returned as null.
- Keep report exports, frontend integration, and generated explanations outside this delivery.

### Acceptance criteria

- Every improvement finding code has an explicit rule; positive signals never add bonus points.
- Duplicate findings and repeated file-level findings cannot apply unbounded penalties.
- Category and overall scores remain integer values from 0 through 100 and are reproducible for reordered equivalent input.
- API responses validate category weights, totals, applied rules, bands, coverage, and fixed warnings.
- Source bodies, repository snapshots, private paths, secrets, commands, processing tokens, and raw policy objects are absent from persistent records.

## Stage 7 — Analysis dashboard

**Status:** Complete

### Scope

- Enable public GitHub URL submission with client-side UX validation and backend validation as authority.
- Display queued, processing, completed, failed, not-found, timeout, network, and malformed-response states.
- Poll one request at a time with AbortController, hidden-tab slowdown, manual retry, and a five-minute UI timeout.
- Render health/category scores, repository structure, technologies, findings, evidence, and fixed warnings with bounded DOM lists.
- Cover keyboard access, visible focus, responsive layout, empty states, safe legacy schema behavior, and error recovery.
- Keep report downloads, authentication, history, WebSockets, and AI outside this stage.

### Acceptance criteria

- A user can submit a supported URL, follow the analysis to a terminal state, and start another analysis.
- A completed schema version 4 result exposes six category scores, findings, evidence, repository metadata, structure summaries, and warnings.
- Versions 1 through 3 remain renderable without crashing; malformed or unknown payloads fail safely.
- Vitest and Playwright cover validation, API parsing, polling, dashboard presentation, accessibility contracts, desktop, and mobile behavior.
- No untrusted HTML, source snippets, repository commands, secrets, or raw payloads are rendered or logged.

## Stage 8 — Quality, delivery, and open-source readiness

**Status:** Complete

### Scope

- Add mocked Playwright desktop/mobile coverage for the complete browser flow.
- Add production-only non-root images, readiness, and explicit migration ownership.
- Strengthen CI with lock, browser, production Compose, and image-build gates.
- Document deployment, operations, limits, backup, rollback, release, and portfolio presentation.
- Validate clean native and Docker Compose workflows, including one real repository smoke.

### Acceptance criteria

- End-to-end tests cover submission, progress, completion, failure, retry, and responsive dashboard
  behavior; report export remains explicitly post-MVP.
- Required CI definitions run backend, frontend, browser, and image checks from a clean checkout.
- A contributor can follow the documentation without undocumented setup steps.
- Operational documentation identifies limits, health signals, cleanup behavior, and recovery procedures.
- A release candidate passes the security invariant review: analyzed repository code is never executed.

## Post-MVP

Private repository access, OAuth, account and team features, pull request or history analysis, automatic issue creation, advanced security scanning, additional deep-language parsers, AI chat, long-term source retention, and billing remain outside the MVP roadmap. They require separately approved requirements and architecture decisions.
