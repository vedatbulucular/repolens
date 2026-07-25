"""Tests for acquisition configuration validation."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from repolens_api.settings import Settings


def test_acquisition_settings_accept_consistent_positive_limits(tmp_path: Path) -> None:
    settings = Settings(
        broker_visibility_timeout_seconds=30,
        acquisition_timeout_seconds=1,
        max_repository_bytes=10,
        max_workspace_bytes=20,
        max_file_count=2,
        max_file_bytes=5,
        max_path_length=10,
        max_path_depth=2,
        workspace_root=tmp_path.resolve(),
        inventory_timeout_seconds=1,
        max_inventory_entries=2,
        max_inventory_directories=1,
        max_inventory_path_length=10,
        max_manifest_bytes=4,
        max_text_read_bytes=3,
        binary_sample_bytes=2,
        max_analysis_warnings=1,
        max_json_nesting_depth=3,
        max_manifest_nodes=10,
        max_technology_findings=4,
        max_technology_evidence_per_finding=2,
        max_entry_points=3,
        source_parse_timeout_seconds=1,
        max_source_file_bytes=5,
        max_structure_files=2,
        max_source_symbols=4,
        max_source_imports=4,
        max_symbols_per_file=2,
        max_imports_per_file=2,
        max_imported_names_per_import=2,
        max_structure_warnings=2,
        quality_analysis_timeout_seconds=1,
        max_quality_findings=4,
        max_quality_related_paths=2,
        max_quality_evidence_items=2,
        max_document_read_bytes=4,
        scoring_timeout_seconds=1,
        max_applied_scoring_rules=3,
        max_scoring_warnings=2,
        max_result_bytes=9,
    )

    assert settings.acquisition_limits().max_workspace_bytes == 20
    assert settings.broker_visibility_timeout_seconds == 30
    assert settings.inventory_limits().max_entries == 2
    assert settings.inventory_limits().binary_sample_bytes == 2
    assert settings.inventory_limits().max_manifest_nodes == 10
    assert settings.source_structure_limits().max_source_file_bytes == 5
    assert settings.quality_limits().max_document_read_bytes == 4
    assert settings.scoring_limits().max_applied_rules == 3
    assert settings.scoring_limits().max_warnings == 2
    assert settings.max_result_bytes == 9


def test_broker_visibility_timeout_loads_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("REPOLENS_API_BROKER_VISIBILITY_TIMEOUT_SECONDS", "45")

    assert Settings().broker_visibility_timeout_seconds == 45


def test_frontend_origin_loads_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("REPOLENS_API_FRONTEND_ORIGIN", "https://dashboard.example")

    assert Settings().frontend_origin == "https://dashboard.example"


def test_production_settings_require_safe_external_endpoints() -> None:
    with pytest.raises(ValidationError, match="debug must be disabled"):
        Settings(
            environment="production",
            debug=True,
            frontend_origin="https://app.example.com",
            database_url="postgresql+asyncpg://user:pass@db.example.com/repolens",
            redis_url="rediss://redis.example.com/0",
        )
    with pytest.raises(ValidationError, match="HTTPS"):
        Settings(
            environment="production",
            frontend_origin="http://app.example.com",
            database_url="postgresql+asyncpg://user:pass@db.example.com/repolens",
            redis_url="rediss://redis.example.com/0",
        )
    with pytest.raises(ValidationError, match="loopback"):
        Settings(
            environment="production",
            frontend_origin="https://app.example.com",
            database_url="postgresql+asyncpg://user:pass@localhost/repolens",
            redis_url="redis://redis.example.com/0",
        )


def test_production_settings_accept_valid_service_endpoints() -> None:
    settings = Settings(
        environment="production",
        frontend_origin="https://app.example.com",
        database_url="postgresql+asyncpg://user:pass@db.internal/repolens",
        redis_url="rediss://redis.internal/0",
    )

    assert settings.environment == "production"
    assert settings.debug is False


def test_frontend_api_and_cors_origins_are_documented_for_compose() -> None:
    repository_root = Path(__file__).resolve().parents[3]
    compose = (repository_root / "compose.yaml").read_text(encoding="utf-8")
    environment_example = (repository_root / ".env.example").read_text(encoding="utf-8")

    assert "NEXT_PUBLIC_API_BASE_URL=http://localhost:8000" in environment_example
    assert "REPOLENS_API_FRONTEND_ORIGIN=http://localhost:3000" in environment_example
    assert "NEXT_PUBLIC_API_BASE_URL:" in compose
    assert "REPOLENS_API_FRONTEND_ORIGIN:" in compose


def test_compose_worker_concurrency_uses_one_documented_setting() -> None:
    repository_root = Path(__file__).resolve().parents[3]
    compose = (repository_root / "compose.yaml").read_text(encoding="utf-8")
    environment_example = (repository_root / ".env.example").read_text(encoding="utf-8")

    compose_setting = '"${REPOLENS_WORKER_CONCURRENCY:-2}"'
    assert compose.count(compose_setting) == 1
    assert "REPOLENS_WORKER_CONCURRENCY=2" in environment_example


def test_inventory_settings_load_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REPOLENS_API_INVENTORY_TIMEOUT_SECONDS", "11")
    monkeypatch.setenv("REPOLENS_API_MAX_ANALYSIS_WARNINGS", "17")
    monkeypatch.setenv("REPOLENS_API_MAX_ENTRY_POINTS", "19")

    limits = Settings().inventory_limits()

    assert limits.timeout_seconds == 11
    assert limits.max_warnings == 17
    assert limits.max_entry_points == 19


def test_result_byte_limit_default_and_environment_override(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert Settings().max_result_bytes == 2_097_152

    monkeypatch.setenv("REPOLENS_API_MAX_RESULT_BYTES", "4096")

    assert Settings().max_result_bytes == 4096


def test_source_structure_settings_load_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("REPOLENS_API_SOURCE_PARSE_TIMEOUT_SECONDS", "13")
    monkeypatch.setenv("REPOLENS_API_MAX_SOURCE_SYMBOLS", "2111")
    monkeypatch.setenv("REPOLENS_API_MAX_IMPORTED_NAMES_PER_IMPORT", "23")

    limits = Settings().source_structure_limits()

    assert limits.timeout_seconds == 13
    assert limits.max_source_symbols == 2111
    assert limits.max_imported_names_per_import == 23


def test_quality_settings_load_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("REPOLENS_API_QUALITY_ANALYSIS_TIMEOUT_SECONDS", "7")
    monkeypatch.setenv("REPOLENS_API_MAX_QUALITY_FINDINGS", "31")
    monkeypatch.setenv("REPOLENS_API_MAX_QUALITY_RELATED_PATHS", "11")
    monkeypatch.setenv("REPOLENS_API_MAX_QUALITY_EVIDENCE_ITEMS", "13")
    monkeypatch.setenv("REPOLENS_API_MAX_DOCUMENT_READ_BYTES", "4096")

    limits = Settings().quality_limits()

    assert limits.timeout_seconds == 7
    assert limits.max_findings == 31
    assert limits.max_related_paths == 11
    assert limits.max_evidence_items == 13
    assert limits.max_document_read_bytes == 4_096


def test_scoring_settings_load_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("REPOLENS_API_SCORING_TIMEOUT_SECONDS", "7")
    monkeypatch.setenv("REPOLENS_API_MAX_APPLIED_SCORING_RULES", "31")
    monkeypatch.setenv("REPOLENS_API_MAX_SCORING_WARNINGS", "13")

    limits = Settings().scoring_limits()

    assert limits.timeout_seconds == 7
    assert limits.max_applied_rules == 31
    assert limits.max_warnings == 13


def test_inventory_settings_are_documented_and_passed_only_to_worker() -> None:
    repository_root = Path(__file__).resolve().parents[3]
    compose = (repository_root / "compose.yaml").read_text(encoding="utf-8")
    environment_example = (repository_root / ".env.example").read_text(encoding="utf-8")
    names = (
        "REPOLENS_API_INVENTORY_TIMEOUT_SECONDS",
        "REPOLENS_API_MAX_INVENTORY_ENTRIES",
        "REPOLENS_API_MAX_INVENTORY_DIRECTORIES",
        "REPOLENS_API_MAX_INVENTORY_PATH_LENGTH",
        "REPOLENS_API_MAX_MANIFEST_BYTES",
        "REPOLENS_API_MAX_TEXT_READ_BYTES",
        "REPOLENS_API_BINARY_SAMPLE_BYTES",
        "REPOLENS_API_MAX_ANALYSIS_WARNINGS",
        "REPOLENS_API_MAX_JSON_NESTING_DEPTH",
        "REPOLENS_API_MAX_MANIFEST_NODES",
        "REPOLENS_API_MAX_TECHNOLOGY_FINDINGS",
        "REPOLENS_API_MAX_TECHNOLOGY_EVIDENCE_PER_FINDING",
        "REPOLENS_API_MAX_ENTRY_POINTS",
        "REPOLENS_API_MAX_RESULT_BYTES",
        "REPOLENS_API_SOURCE_PARSE_TIMEOUT_SECONDS",
        "REPOLENS_API_MAX_SOURCE_FILE_BYTES",
        "REPOLENS_API_MAX_STRUCTURE_FILES",
        "REPOLENS_API_MAX_SOURCE_SYMBOLS",
        "REPOLENS_API_MAX_SOURCE_IMPORTS",
        "REPOLENS_API_MAX_SYMBOLS_PER_FILE",
        "REPOLENS_API_MAX_IMPORTS_PER_FILE",
        "REPOLENS_API_MAX_IMPORTED_NAMES_PER_IMPORT",
        "REPOLENS_API_MAX_STRUCTURE_WARNINGS",
        "REPOLENS_API_QUALITY_ANALYSIS_TIMEOUT_SECONDS",
        "REPOLENS_API_MAX_QUALITY_FINDINGS",
        "REPOLENS_API_MAX_QUALITY_RELATED_PATHS",
        "REPOLENS_API_MAX_QUALITY_EVIDENCE_ITEMS",
        "REPOLENS_API_MAX_DOCUMENT_READ_BYTES",
        "REPOLENS_API_SCORING_TIMEOUT_SECONDS",
        "REPOLENS_API_MAX_APPLIED_SCORING_RULES",
        "REPOLENS_API_MAX_SCORING_WARNINGS",
    )

    for name in names:
        assert f"{name}=" in environment_example
        assert sum(line.lstrip().startswith(f"{name}:") for line in compose.splitlines()) == 1


@pytest.mark.parametrize(
    ("overrides", "expected_message"),
    [
        (
            {"broker_visibility_timeout_seconds": 0},
            "broker visibility timeout must be positive",
        ),
        ({"frontend_origin": "javascript:alert(1)"}, "frontend origin must be an HTTP origin"),
        ({"acquisition_timeout_seconds": 0}, "must be positive"),
        (
            {"max_file_bytes": 11, "max_repository_bytes": 10},
            "max file bytes cannot exceed max repository bytes",
        ),
        (
            {"max_repository_bytes": 21, "max_workspace_bytes": 20},
            "max repository bytes cannot exceed max workspace bytes",
        ),
        ({"workspace_root": Path("relative")}, "workspace root must be an absolute path"),
        ({"inventory_timeout_seconds": 0}, "inventory limits must be positive"),
        (
            {"max_inventory_entries": 3},
            "inventory entry limit cannot exceed acquisition entry limit",
        ),
        (
            {"max_inventory_directories": 3},
            "inventory directory limit cannot exceed inventory entry limit",
        ),
        (
            {"max_inventory_path_length": 11},
            "inventory path limit cannot exceed acquisition path limit",
        ),
        (
            {"max_manifest_bytes": 6},
            "manifest read limit cannot exceed acquisition file limit",
        ),
        (
            {"max_text_read_bytes": 6},
            "text read limit cannot exceed acquisition file limit",
        ),
        (
            {"binary_sample_bytes": 4},
            "binary sample limit cannot exceed text read limit",
        ),
        ({"max_json_nesting_depth": 0}, "inventory limits must be positive"),
        ({"max_manifest_nodes": 0}, "inventory limits must be positive"),
        ({"max_technology_findings": 0}, "inventory limits must be positive"),
        (
            {"max_technology_evidence_per_finding": 0},
            "inventory limits must be positive",
        ),
        ({"max_entry_points": 0}, "inventory limits must be positive"),
        ({"source_parse_timeout_seconds": 0}, "source structure limits must be positive"),
        (
            {"max_source_file_bytes": 6},
            "source parse file limit cannot exceed acquisition file limit",
        ),
        (
            {"max_structure_files": 3},
            "structure file limit cannot exceed inventory entry limit",
        ),
        (
            {"max_symbols_per_file": 5},
            "per-file symbol limit cannot exceed total symbol limit",
        ),
        (
            {"max_imports_per_file": 5},
            "per-file import limit cannot exceed total import limit",
        ),
        ({"max_structure_warnings": 0}, "source structure limits must be positive"),
        ({"quality_analysis_timeout_seconds": 0}, "quality analysis limits must be positive"),
        ({"scoring_timeout_seconds": 0}, "scoring limits must be positive"),
        ({"max_applied_scoring_rules": 0}, "scoring limits must be positive"),
        ({"max_scoring_warnings": 0}, "scoring limits must be positive"),
        (
            {"max_document_read_bytes": 6},
            "quality document read limit cannot exceed acquisition file limit",
        ),
        ({"max_result_bytes": 0}, "result byte limit must be positive"),
        ({"max_result_bytes": -1}, "result byte limit must be positive"),
    ],
)
def test_acquisition_settings_reject_unsafe_values(
    tmp_path: Path,
    overrides: dict[str, object],
    expected_message: str,
) -> None:
    values: dict[str, object] = {
        "broker_visibility_timeout_seconds": 30,
        "acquisition_timeout_seconds": 1,
        "max_repository_bytes": 10,
        "max_workspace_bytes": 20,
        "max_file_count": 2,
        "max_file_bytes": 5,
        "max_path_length": 10,
        "max_path_depth": 2,
        "workspace_root": tmp_path.resolve(),
        "inventory_timeout_seconds": 1,
        "max_inventory_entries": 2,
        "max_inventory_directories": 1,
        "max_inventory_path_length": 10,
        "max_manifest_bytes": 4,
        "max_text_read_bytes": 3,
        "binary_sample_bytes": 2,
        "max_analysis_warnings": 1,
        "max_json_nesting_depth": 3,
        "max_manifest_nodes": 10,
        "max_technology_findings": 4,
        "max_technology_evidence_per_finding": 2,
        "max_entry_points": 3,
        "source_parse_timeout_seconds": 1,
        "max_source_file_bytes": 5,
        "max_structure_files": 2,
        "max_source_symbols": 4,
        "max_source_imports": 4,
        "max_symbols_per_file": 2,
        "max_imports_per_file": 2,
        "max_imported_names_per_import": 2,
        "max_structure_warnings": 2,
        "quality_analysis_timeout_seconds": 1,
        "max_quality_findings": 4,
        "max_quality_related_paths": 2,
        "max_quality_evidence_items": 2,
        "max_document_read_bytes": 4,
        "scoring_timeout_seconds": 1,
        "max_applied_scoring_rules": 3,
        "max_scoring_warnings": 2,
        "max_result_bytes": 9,
    }
    values.update(overrides)

    with pytest.raises(ValidationError, match=expected_message):
        Settings.model_validate(values)
