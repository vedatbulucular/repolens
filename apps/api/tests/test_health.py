"""Tests for the API health endpoint."""

from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from repolens_api.main import app

client = TestClient(app)


def test_health_returns_service_status() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "repolens-api",
        "version": "0.1.0",
    }


def test_readiness_reports_safe_dependency_states(monkeypatch: pytest.MonkeyPatch) -> None:
    check = AsyncMock(return_value=("ok", "ok"))
    monkeypatch.setattr("repolens_api.main.check_dependencies", check)

    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "service": "repolens-api",
        "version": "0.1.0",
        "checks": {"database": "ok", "redis": "ok"},
    }


def test_readiness_failure_never_leaks_connection_details(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    check = AsyncMock(return_value=("unavailable", "ok"))
    monkeypatch.setattr("repolens_api.main.check_dependencies", check)

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "service": "repolens-api",
        "version": "0.1.0",
        "checks": {"database": "unavailable", "redis": "ok"},
    }
    serialized = response.text.lower()
    assert "postgresql" not in serialized
    assert "password" not in serialized
    assert "traceback" not in serialized


def test_cors_allows_only_the_configured_frontend_origin() -> None:
    allowed = client.options(
        "/api/v1/analyses",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    rejected = client.options(
        "/api/v1/analyses",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "POST" in allowed.headers["access-control-allow-methods"]
    assert rejected.status_code == 400
    assert "access-control-allow-origin" not in rejected.headers


def test_openapi_metadata_identifies_the_api() -> None:
    assert app.title == "RepoLens API"
    assert app.version == "0.1.0"
