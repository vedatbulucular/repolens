# RepoLens release checklist

Use this checklist for the planned `0.1.0` release candidate. A checkbox is evidence to collect,
not a claim that a remote action has already happened.

## Source and quality

- [ ] `main` is clean, protected, and matches the reviewed release commit.
- [ ] GitHub Actions backend, frontend, browser E2E, and production image jobs are green.
- [ ] Backend lock, Ruff format/lint, mypy, and pytest checks pass.
- [ ] Frozen pnpm install, ESLint, TypeScript, Vitest, production build, and Playwright pass.
- [ ] `git diff --check` and secret/path scans are clean.

## Environment and infrastructure

- [ ] Production variables were validated from `.env.production.example`.
- [ ] Secrets are stored outside Git and rotated from any setup-time values.
- [ ] HTTPS, exact CORS origins, private database/Redis networking, and persistent database storage
      are configured.
- [ ] Database backup and restore procedures were tested.
- [ ] Migration completed once before API/worker rollout.
- [ ] API, worker, and web production images build and run as non-root users.
- [ ] `/health`, `/ready`, worker health, resource limits, and graceful shutdown were verified.

## Product smoke

- [ ] A public GitHub URL progresses through queued/processing to completed.
- [ ] The result is schema version 4 with six categories and safe findings.
- [ ] Workspace cleanup reports zero entries and the database contains one result for the analysis.
- [ ] Existing results remain readable after API restart.
- [ ] Desktop and mobile dashboard states were reviewed.
- [ ] No raw source, secrets, stack traces, connection URLs, or system paths appear in UI/logs.

## Portfolio and release

- [ ] Current screenshots were captured using `docs/screenshots/README.md`.
- [ ] README links, GitHub topics, contribution guidance, security policy, and license were reviewed.
- [ ] `CHANGELOG.md` was moved from Unreleased to the actual release date.
- [ ] Rollback owner, prior image references, and migration compatibility note are recorded.
- [ ] Maintainer manually creates the signed/annotated `v0.1.0` tag after approval.
- [ ] Maintainer manually creates the GitHub Release from the final changelog.
