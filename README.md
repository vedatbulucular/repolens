# RepoLens

[![CI](https://github.com/vedatbulucular/repolens/actions/workflows/ci.yml/badge.svg)](https://github.com/vedatbulucular/repolens/actions/workflows/ci.yml)

RepoLens is an open-source platform for analyzing public GitHub repositories and helping developers
understand unfamiliar codebases. It combines deterministic rules, bounded file inspection,
syntax-tree parsing, measurable signals, and explainable scoring without executing repository code.

## Purpose

RepoLens is intended to help students, junior developers, open-source maintainers, technical recruiters, and engineers joining an unfamiliar project answer practical onboarding questions:

- How is the repository organized?
- Which languages, frameworks, and entry points matter?
- Is the documentation and test setup sufficient?
- Which maintainability improvements should be prioritized?
- How was the repository health score calculated?

## Key features

- Canonical public GitHub URL validation and asynchronous analysis lifecycle.
- Hardened acquisition without hooks, submodules, LFS smudging, prompts, or repository-code
  execution.
- Deterministic inventory, technology, entry-point, and source-structure extraction.
- Evidence-backed findings and explainable health scoring across six categories.
- Typed schema v1–v4 API and accessible, responsive dashboard.
- Non-root production images, explicit migration ownership, readiness checks, and CI quality gates.

## Screenshots

### Analyze a public GitHub repository

Submit a public GitHub repository URL to start a safe, deterministic analysis.

![RepoLens repository analysis form](docs/screenshots/01-home.png)

### Explainable repository health score

RepoLens presents an overall health score, confidence level, and six weighted category scores.

![RepoLens health score and category scores](docs/screenshots/02-health-score.png)

### Actionable quality findings

Improvement opportunities and verified positive signals are grouped by severity and category.

![RepoLens quality findings](docs/screenshots/03-quality-findings.png)

<details>
<summary>View more dashboard screenshots</summary>

### Repository overview and technology detection

The dashboard summarizes files, directories, languages, technologies, important files, and entry points.

![RepoLens repository overview](docs/screenshots/04-repository-overview.png)

### Source structure analysis

Supported Python, JavaScript, and TypeScript files are parsed without executing repository code.

![RepoLens source structure analysis](docs/screenshots/05-code-structure.png)

</details>

## Development status

RepoLens has completed **Stage 8: production and release readiness** and is preparing the `0.1.0`
MVP. The repository provides the full anonymous public-repository flow from URL submission through
queued/processing status to an accessible completed-result dashboard.

The production reference adds standalone images, non-root containment, a one-shot migration role,
dependency readiness, mocked browser CI, deployment guidance, and a release checklist. Report
exports, authentication, analysis history, private repositories, vulnerability analysis, and
generated explanations remain outside the MVP.

## Technology stack

| Area | Technology |
| --- | --- |
| Web | Next.js, React, TypeScript, Tailwind CSS |
| Web quality | ESLint, TypeScript, Vitest, Testing Library |
| Browser E2E | Playwright |
| API | FastAPI, Python, Pydantic Settings, SQLAlchemy, Alembic, Python AST, Tree-sitter |
| API quality | Ruff, mypy, pytest |
| Package management | pnpm for the web app, uv for the API |
| Persistence and jobs | PostgreSQL, Redis, and Celery |
| Local infrastructure | Docker Compose |
| Continuous integration | GitHub Actions |

## Analysis pipeline

```text
Browser -> FastAPI -> PostgreSQL analysis row -> Redis/Celery worker
        -> bounded Git acquisition -> deterministic inventory and parsers
        -> fixed quality findings -> explainable scoring -> schema v4 result
        -> accessible dashboard
```

PostgreSQL is the lifecycle source of truth. Repository snapshots exist only in bounded worker
tmpfs, are treated as untrusted data, and are removed before result completion.

## Repository structure

```text
repolens/
|-- apps/
|   |-- api/                    # FastAPI service and backend tests
|   `-- web/                    # Next.js App Router application and tests
|-- docs/
|   |-- decisions/              # Architecture decision records
|   |-- architecture.md         # Current and planned system boundaries
|   |-- deployment.md           # Provider-independent production guidance
|   |-- development-roadmap.md  # Stages 0-8 and acceptance criteria
|   |-- release-checklist.md    # 0.1.0 release evidence
|   |-- screenshots/            # README and portfolio screenshots
|   `-- product-requirements.md # MVP scope and product constraints
|-- .github/workflows/          # Continuous integration
|-- .env.example                # Documented local defaults; no secrets
|-- .env.production.example     # Production variable contract; placeholders only
|-- compose.yaml                # Web, API, worker, PostgreSQL, and Redis services
|-- compose.production.yaml     # Production container reference
|-- AGENTS.md                   # Persistent repository instructions
|-- CONTRIBUTING.md             # Contribution workflow
`-- README.md
```

Shared packages are intentionally absent. They will be introduced only when two or more implemented components have a concrete need for the same code or contract.

## Requirements

Choose either Docker or the native toolchain.

For Docker-based development:

- Docker Desktop or Docker Engine with Docker Compose v2

For development without Docker:

- Node.js 22.12 or later
- pnpm 11.9.0 (the release pinned by the root `packageManager` field)
- Python 3.12 or later
- [uv](https://docs.astral.sh/uv/)

PostgreSQL, Redis, Git, and trusted CA certificates are required for the native API worker. The Docker worker image includes Git and CA certificates; the API image does not add Git. The web landing page can still run independently.

## Run with Docker Compose

Create a local environment file from the documented example:

```bash
# macOS or Linux
cp .env.example .env
```

```powershell
# Windows PowerShell
Copy-Item .env.example .env
```

Build the images and start the infrastructure from the repository root:

```bash
docker compose build
docker compose up -d postgres redis
```

Apply the database migration before starting the API and worker:

```bash
docker compose run --rm api alembic upgrade head
```

Migrations are not applied automatically. Run this command after a fresh setup and whenever the checked-in migration revision changes.

Start all services:

```bash
docker compose up
```

The web application is available at `http://localhost:3000`. API liveness is available at
`http://localhost:8000/health`, dependency readiness at `http://localhost:8000/ready`, and
interactive API documentation at `http://localhost:8000/docs`. The worker has no public port.

The browser uses `NEXT_PUBLIC_API_BASE_URL` (default `http://localhost:8000`) as its single API base URL. The API permits only `REPOLENS_API_FRONTEND_ORIGIN` (default `http://localhost:3000`) for browser CORS requests. Change both values together when using custom local ports or origins.

The worker runs as UID/GID 65534 with all Linux capabilities dropped, no-new-privileges enabled, and a read-only root filesystem. Only its bounded runtime and repository tmpfs mounts are writable. PostgreSQL and Redis publish their development ports on `127.0.0.1` only, so the documented native workflow remains available without exposing those services on LAN interfaces.

Stop the environment with:

```bash
docker compose down
```

Add `--volumes` only when you deliberately want to delete local PostgreSQL and Redis development data.

## Production container reference

`compose.production.yaml` uses production-only images, a one-shot migration service, exact
environment requirements, non-root application users, read-only filesystems, and bounded
resources. It is a deployment reference, not a substitute for managed secrets, network controls,
backups, or TLS termination.

```bash
cp .env.production.example .env.production
# Replace every CHANGE_ME through a secure secret workflow.
docker compose --env-file .env.production -f compose.production.yaml config
docker compose --env-file .env.production -f compose.production.yaml up -d
```

Read the [deployment guide](docs/deployment.md) first. Never use development credentials or
localhost origins in production.

## Run without Docker

Install dependencies from the repository root:

```bash
pnpm install --frozen-lockfile
uv --directory apps/api sync --locked --all-groups
```

Start PostgreSQL and Redis, then migrate the local database:

```bash
docker compose up -d postgres redis
uv --directory apps/api run alembic upgrade head
```

Start the web development server:

```bash
pnpm dev:web
```

In another terminal, start the API development server:

```bash
pnpm dev:api
```

In another terminal, start the Celery worker. Native workers use an operating-system temporary directory by default; set an absolute `REPOLENS_API_WORKSPACE_ROOT` when an explicit location is required:

```bash
uv --directory apps/api run celery --app repolens_api.celery_app:celery_app worker --loglevel info
```

## Analysis lifecycle API

Create a queued analysis for a supported public GitHub URL:

```bash
curl -X POST http://localhost:8000/api/v1/analyses \
  -H "Content-Type: application/json" \
  -d '{"repository_url":"https://github.com/openai/openai-python.git"}'
```

Read its current state, including a safe `error_code` when acquisition fails, using the returned identifier:

```bash
curl http://localhost:8000/api/v1/analyses/ANALYSIS_ID
```

After the worker reports `completed`, read the persisted deterministic result:

```bash
curl http://localhost:8000/api/v1/analyses/ANALYSIS_ID/result
```

New analyses produce schema version 4. It retains the version 1 inventory fields, version 2 source-structure data, and version 3 quality findings, then adds a deterministic health score:

```json
{
  "result_schema_version": 4,
  "repository_summary": {"regular_file_count": 12},
  "languages": [{"name": "Python", "file_count": 8}],
  "important_files": [{"kind": "readme", "paths": ["README.md"]}],
  "technologies": [{"name": "FastAPI", "evidence": [{"relative_path": "pyproject.toml"}]}],
  "entry_points": [{"kind": "python_module", "relative_path": "src/main.py"}],
  "warnings": [],
  "code_structure": {
    "summary": {
      "supported_source_file_count": 8,
      "parsed_file_count": 8,
      "total_symbol_count": 24
    },
    "files": [{"relative_path": "src/main.py", "parse_status": "parsed"}],
    "symbols": [{"relative_path": "src/main.py", "kind": "function", "name": "create_app"}],
    "imports": [{"relative_path": "src/main.py", "module": "fastapi"}],
    "warnings": []
  },
  "quality_findings": {
    "summary": {
      "total_finding_count": 1,
      "high_count": 0,
      "medium_count": 0,
      "low_count": 0,
      "info_count": 1,
      "category_counts": [{"category": "testing", "count": 1}],
      "positive_signal_count": 1,
      "improvement_finding_count": 0
    },
    "findings": [
      {
        "code": "test_ci_integration_present",
        "category": "testing",
        "severity": "info",
        "title": "Tests run in CI",
        "message": "Test files and a reliable CI test signal were both detected.",
        "recommendation": "Keep CI test commands aligned with the documented local workflow.",
        "evidence": [{"kind": "test_file_count", "value": 12}],
        "related_paths": [".github/workflows/ci.yml"]
      }
    ],
    "warnings": []
  },
  "health_score": {
    "overall_score": 100,
    "health_band": "excellent",
    "health_band_message": "Repository readiness signals are excellent within the analyzed scope.",
    "confidence": "high",
    "category_scores": [
      {
        "category": "documentation",
        "score": 100,
        "weight": 20,
        "weighted_contribution": 20,
        "penalty_total": 0,
        "improvement_finding_count": 0,
        "positive_signal_count": 1,
        "applied_rules": [],
        "summary_code": "no_penalties"
      }
    ],
    "coverage": {
      "inventory_available": true,
      "code_structure_available": true,
      "quality_findings_available": true,
      "parsed_source_file_count": 8,
      "parse_error_file_count": 0,
      "quality_warning_count": 0,
      "scoring_warning_count": 0,
      "evaluated_category_count": 6
    },
    "total_penalty_points": 0,
    "total_positive_signal_count": 1,
    "warnings": []
  }
}
```

The abbreviated objects above omit other typed counters, five category rows, and metadata. Existing schema version 1 rows remain readable and return `code_structure`, `quality_findings`, and `health_score` as null. Version 2 requires `code_structure`; version 3 additionally requires `quality_findings`; both return `health_score: null`. Version 4 requires all three typed objects. The actual response also includes the analysis identifier, canonical repository identity, and lifecycle timestamps. It never includes README or CI text, source bodies, snippets, docstrings, literals, default values, processing tokens, workspace paths, dependency versions, script commands, Git output, parser exceptions, internal policy objects, or internal exceptions. Queued and processing analyses return `analysis_not_ready`; failed analyses return `analysis_failed`; a legacy completed record without a result returns `analysis_result_missing`.

Only exact `https://github.com/{owner}/{repository}` URLs are accepted, with an optional trailing slash or `.git` suffix. Query strings, fragments, credentials, ports, extra path segments, SSH syntax, IP addresses, localhost, non-HTTPS schemes, and other hosts are rejected. Accepted values are stored as `https://github.com/{owner}/{repository}`.

API errors use `application/problem+json`. A malformed analysis UUID returns `422` with type `invalid_request`; a well-formed UUID with no corresponding record returns `404` with type `analysis_not_found`.

The worker uses only the canonical URL loaded from PostgreSQL. It performs a depth-one, single-branch, tags-free HTTPS clone with prompts, credential helpers, submodule recursion, LFS smudging, repository hooks, unsafe protocols, and HTTP redirects disabled. While the validated repository context is open, deterministic modules inspect bounded metadata and allowlisted text, parse supported source as inert data, and derive fixed quality findings without executing repository code. The complete file inventory, document text, CI text, and parser intermediates remain in memory; only the explicit versioned result is stored.

The default acquisition limits are 60 seconds, 100 MiB of checked-out regular files, 256 MiB for the complete temporary workspace, 20,000 filesystem entries, 5 MiB per file, a 512-character relative path, and a maximum path depth of 40. Inventory has its own 20-second timeout and bounded entry, directory, path, manifest, text-read, warning, evidence, and entry-point limits. Source analysis has a 30-second total deadline, parses at most 5,000 supported files and 512 KiB per file, and bounds repository-wide and per-file symbols, imports, imported names, and warnings. Quality analysis has a 15-second monotonic total deadline, reads at most 256 KiB per candidate document, and bounds findings to 500, related paths to 20 per finding, and evidence items to 20 per finding. Scoring has a 5-second monotonic deadline, at most 200 applied rules, and at most 100 safe warnings. The serialized result remains limited to 2 MiB. The Docker worker uses concurrency 2, a 640 MiB repository tmpfs, a 64 MiB runtime tmpfs, 1536 MiB of memory, 2 CPUs, 64 PIDs, 64 MiB of shared memory, and a 90-second stop grace period. Configure the corresponding `REPOLENS_API_*` and `REPOLENS_WORKER_*` variables documented in `.env.example` to change these bounds. Docker Compose cannot restrict egress by DNS name; domain-based GitHub egress enforcement belongs to deployment infrastructure.

Celery acknowledges tasks after successful finalization and re-delivers worker-lost tasks. The Redis visibility timeout defaults to 300 seconds, while PostgreSQL remains the source of truth for analysis state. Claim, external repository work, and finalization use separate short database-session boundaries. Cleanup finishes before the single transaction that persists the result and marks the analysis completed. A normal SIGTERM initiates Celery warm shutdown and gives active work time to clean its workspace.

## Demo repository examples

These public repositories are useful demonstrations; their contents can change, so expected score
values are intentionally not fixed:

- `https://github.com/octocat/Hello-World` — very small repository and minimal-result states.
- `https://github.com/pallets/flask` — Python structure, documentation, tests, and packaging.
- `https://github.com/expressjs/express` — JavaScript structure, manifests, tests, and automation.

CI uses mocked API routes and never depends on these repositories. A real repository is used only
for an explicit local or deployment smoke test.

## Dashboard

The dashboard shows health score and band, confidence, six category scores, quality findings,
positive signals, repository metrics, languages, technologies, important files, entry points,
source structure, and bounded warnings. It never renders source bodies or repository commands.

The screenshots above demonstrate a real public-repository analysis. Additional screenshot guidance
is available in [docs/screenshots/README.md](docs/screenshots/README.md).

## Quality checks

Run all backend and frontend lint checks from the repository root:

```bash
pnpm lint
```

Run all backend and frontend type checks and tests, then build the web application:

```bash
pnpm type-check
pnpm test
pnpm build:web
```

Run the mocked browser E2E scenarios after installing Playwright Chromium:

```bash
pnpm --dir apps/web exec playwright install chromium
pnpm --dir apps/web test:e2e
```

Validate the Compose definition with:

```bash
docker compose config
```

## MVP roadmap

1. **Stage 0 — Foundation (complete):** monorepo scaffold, health endpoint, landing page, tests, Compose, CI, and documentation.
2. **Stage 1 — Analysis lifecycle (complete):** canonical public GitHub URLs, analysis records, status API, and queued jobs.
3. **Stage 2 — Safe acquisition (complete):** bounded shallow clone, temporary workspaces, safe failures, guaranteed cleanup, and hardened worker containment.
4. **Stage 3A — Inventory and detection (complete):** bounded file inventory, manifest parsing, language and technology detection, entry-point evidence, result persistence, and worker integration.
5. **Stage 4 — Source parsing (complete):** bounded Python AST and TypeScript/JavaScript Tree-sitter symbol, import, export, and warning extraction.
6. **Stage 5 — Quality findings (complete):** deterministic evidence-backed findings, positive signals, safe recommendations, and schema version 3.
7. **Stage 6 — Repository health scoring (complete):** deterministic category and overall scores, health bands, applied-rule explanations, confidence/coverage, and schema version 4.
8. **Stage 7 — Dashboard (complete):** URL submission, lifecycle polling, safe errors, responsive schema v1–4 result presentation, accessibility, and frontend E2E coverage.
9. **Stage 8 — Release readiness (complete):** production images, readiness, migration ownership,
   CI browser/image gates, deployment/release guidance, and portfolio documentation.

See the [development roadmap](docs/development-roadmap.md) for milestone boundaries and acceptance criteria.

## MVP limitations and post-MVP roadmap

RepoLens 0.1.0 supports public GitHub repositories and deterministic Python,
TypeScript/JavaScript-oriented analysis. It does not provide accounts, private repository access,
history, exports, vulnerability scanning, scheduled analysis, repository comparison, or generated
explanations. Health scores are onboarding/readiness heuristics, not security or absolute
software-quality assessments.

Post-MVP work requires separately approved product and security decisions. See the
[roadmap](docs/development-roadmap.md), [0.1.0 changelog](CHANGELOG.md), and
[release checklist](docs/release-checklist.md).

## Security principle

**RepoLens must never execute code or scripts from an analyzed repository.** Untrusted repositories are treated as data only: no import, dependency installation, build command, test command, hook, or application entry point may be run. The worker enforces explicit acquisition, inventory, source-parser, document-read, quality-finding, scoring, evidence, related-path, and total analysis limits; rejects all symbolic links; stores source only temporarily; removes it before result finalization; and runs with a read-only root filesystem and bounded writable tmpfs mounts.

## Contributing

Contributions are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request. Keep changes within the active milestone, include tests for behavior changes, and explain the purpose of any new dependency.

For a concise project presentation, see the bilingual
[portfolio summary](docs/portfolio-summary.md).

## License

RepoLens is available under the [MIT License](LICENSE).
