# ADR 0010: Production readiness boundary

- **Status:** Accepted
- **Date:** 2026-07-25

## Context

The Stage 7 MVP had a complete local user flow but development-only images, manual migration
startup, and liveness without dependency readiness. Release preparation needs predictable images,
an explicit environment contract, provider-independent operations, and CI evidence without
changing deterministic analysis or adding product scope.

## Decision

- Keep `compose.yaml` as the local development workflow and add a separate
  `compose.production.yaml` reference.
- Build standalone, production-only web, API, and worker targets. Application containers run
  non-root with read-only filesystems, dropped capabilities, no-new-privileges, bounded resources,
  and only explicit tmpfs writes. Git remains exclusive to the worker image.
- Run Alembic through one non-root, one-shot `migrate` service. API and worker require successful
  migration completion instead of racing migrations during replica startup.
- Keep `/health` as cheap liveness and add bounded `/ready` checks for PostgreSQL and Redis.
  Readiness exposes fixed states only, never connection or exception details.
- Define development values in `.env.example` and the production contract in
  `.env.production.example`. Production mode requires HTTPS frontend origin, non-loopback
  dependencies, debug disabled, and validated bounded limits.
- Extend CI with backend lock verification, mocked Playwright desktop/mobile flows, production
  Compose validation, and three production image builds. No CI test depends on a mutable external
  repository and no image is pushed.
- Document deployment, rollback, release evidence, screenshots, and portfolio presentation without
  claiming a live deployment.

## Consequences

Deployments must inject the browser API URL at web image build time and run migration ownership as
a release step. PostgreSQL remains durable state; worker workspaces remain ephemeral. Readiness
creates small bounded dependency traffic, while liveness remains dependency-free.

This ADR deliberately does not add authentication, accounts, private repositories, history, AI,
exports, new scoring rules, or a result schema. Those features need separate post-MVP requirements
and threat-model decisions. RepoLens 0.1.0 ends at a deterministic public-repository MVP with
production and release guidance, not a hosted service guarantee.
