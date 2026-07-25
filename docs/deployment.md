# Production deployment guide

This guide describes a provider-independent deployment of RepoLens 0.1.0. It does not create
cloud resources and does not replace a provider's security, backup, or networking guidance.

## Services

Run five roles: the Next.js `web` service, FastAPI `api`, Celery `worker`, persistent PostgreSQL,
and persistent Redis. Run database migrations as a separate one-shot release task before starting
or replacing API and worker instances. `compose.production.yaml` is an executable reference for
these roles; managed PostgreSQL and Redis may replace its bundled services.

## Environment contract

Start from `.env.production.example` and inject real values through the deployment platform's
secret manager. Never commit the populated file.

- `NEXT_PUBLIC_API_BASE_URL` is compiled into the browser bundle and must be the public HTTPS API
  origin.
- `REPOLENS_API_FRONTEND_ORIGIN` must be the exact public HTTPS web origin.
- `REPOLENS_API_DATABASE_URL` must use `postgresql+asyncpg` and contain URL-encoded credentials.
- `REPOLENS_API_REDIS_URL` must use `redis` or `rediss`; prefer TLS when traffic leaves a trusted
  private network.
- `REPOLENS_API_ENVIRONMENT=production` disables loopback dependency URLs, plaintext frontend
  origins, and debug mode.
- Acquisition, inventory, parsing, quality, scoring, worker, tmpfs, and result limits are listed in
  `.env.production.example`. Change them only after capacity and abuse-risk review.

## Build and migration

Build the three production targets:

```bash
docker build --target production -t repolens-api:0.1.0 apps/api
docker build --target worker-production -t repolens-worker:0.1.0 apps/api
docker build --target production \
  --file apps/web/Dockerfile \
  --build-arg NEXT_PUBLIC_API_BASE_URL=https://api.example.com \
  -t repolens-web:0.1.0 .
```

Apply migrations exactly once per release:

```bash
docker run --rm --env-file /secure/path/repolens.env repolens-api:0.1.0 \
  alembic upgrade head
```

With the reference Compose file, `migrate` runs once and API/worker startup requires its successful
completion:

```bash
docker compose --env-file /secure/path/repolens.env \
  -f compose.production.yaml up -d
```

Do not make every API or worker replica run migrations; concurrent migration ownership is a
deployment concern.

## Health, HTTPS, and networking

- `GET /health` is a cheap process liveness check.
- `GET /ready` checks PostgreSQL and Redis within a bounded timeout. It returns only fixed
  `ok`/`unavailable` states and HTTP 503 when not ready.
- Terminate HTTPS at a trusted ingress or platform proxy. Redirect HTTP to HTTPS and preserve the
  exact configured origins.
- Keep PostgreSQL and Redis on private networks with no public ports.
- The worker requires outbound HTTPS access to public GitHub repositories. Docker Compose cannot
  enforce hostname-based egress; implement allowlisting at the deployment network or proxy layer.

## Storage, workspaces, and resources

PostgreSQL data must use durable storage and scheduled, restore-tested backups. Redis persistence
reduces queue loss but PostgreSQL remains the analysis lifecycle source of truth.

The worker stores acquired repositories only in `/tmp/repolens-workspaces`, a bounded tmpfs. It
removes each workspace on success, failure, cancellation, and timeout. Never mount this path to
durable storage. A starting allocation is 2 CPU and 1536 MiB per concurrency-2 worker, 1 CPU and
512 MiB for API, and 1 CPU and 512 MiB for web. Measure real workloads before scaling.

## Logs and rollback

Collect application stdout/stderr, container restarts, readiness failures, Celery task failures,
database saturation, Redis availability, worker memory, and tmpfs usage. Do not log repository
contents, connection URLs, credentials, source text, workspace paths, or complete result payloads.

For rollback, retain the previous immutable images and database backup. Stop new analysis intake,
allow or terminate workers according to the documented grace period, restore only when the schema
is incompatible, deploy the prior images, and run the smoke checklist. RepoLens 0.1.0 migrations
are additive, but every future release must document its own downgrade safety.

## Post-deployment smoke checklist

1. Confirm migration completion and healthy PostgreSQL/Redis.
2. Confirm `/health` returns 200 and `/ready` returns 200 without infrastructure details.
3. Open the web origin over HTTPS and verify CORS from that exact origin.
4. Analyze one small public repository and wait for `completed`.
5. Confirm schema version 4, health score, six categories, findings, and code structure.
6. Confirm one result row and an empty worker workspace after completion.
7. Restart API and verify the existing result remains readable.
8. Review logs for secrets, source content, connection strings, and unexpected retries.
