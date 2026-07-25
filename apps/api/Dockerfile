FROM ghcr.io/astral-sh/uv:0.9.30-python3.12-bookworm-slim AS runtime-base

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH=/app/src \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project \
    && rm -rf /root/.cache/uv

FROM runtime-base AS development

EXPOSE 8000
CMD ["uvicorn", "repolens_api.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload", "--app-dir", "src"]

FROM runtime-base AS production

COPY --chown=65534:65534 src ./src
COPY --chown=65534:65534 migrations ./migrations
COPY --chown=65534:65534 alembic.ini ./

USER 65534:65534
EXPOSE 8000
CMD ["uvicorn", "repolens_api.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]

FROM runtime-base AS worker-base

USER root
RUN apt-get update \
    && apt-get install --yes --no-install-recommends ca-certificates git \
    && rm -rf /var/lib/apt/lists/*

FROM worker-base AS worker-development

USER 65534:65534
CMD ["celery", "--app", "repolens_api.celery_app:celery_app", "worker", "--loglevel", "info", "--concurrency", "2"]

FROM worker-base AS worker-production

COPY --chown=65534:65534 src ./src

USER 65534:65534
CMD ["celery", "--app", "repolens_api.celery_app:celery_app", "worker", "--loglevel", "info", "--concurrency", "2"]
