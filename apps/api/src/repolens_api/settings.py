"""Environment-backed application settings."""

from functools import lru_cache
from pathlib import Path
from tempfile import gettempdir
from typing import Literal
from urllib.parse import urlsplit

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from repolens_api.acquisition.contracts import AcquisitionLimits
from repolens_api.code_structure.contracts import SourceStructureLimits
from repolens_api.inventory.contracts import InventoryLimits
from repolens_api.quality_findings.contracts import QualityLimits
from repolens_api.scoring.contracts import ScoringLimits


class Settings(BaseSettings):
    """Runtime settings loaded from REPOLENS_API-prefixed variables."""

    model_config = SettingsConfigDict(
        env_prefix="REPOLENS_API_",
        case_sensitive=False,
        extra="ignore",
    )

    debug: bool = False
    environment: Literal["development", "test", "production"] = "development"
    frontend_origin: str = "http://localhost:3000"
    database_url: str = "postgresql+asyncpg://repolens:repolens-local@localhost:5432/repolens"
    redis_url: str = "redis://localhost:6379/0"
    readiness_timeout_seconds: float = 2.0
    broker_visibility_timeout_seconds: int = 300
    acquisition_timeout_seconds: int = 60
    max_repository_bytes: int = 104_857_600
    max_workspace_bytes: int = 268_435_456
    max_file_count: int = 20_000
    max_file_bytes: int = 5_242_880
    max_path_length: int = 512
    max_path_depth: int = 40
    workspace_root: Path = Path(gettempdir()) / "repolens-workspaces"
    inventory_timeout_seconds: int = 20
    max_inventory_entries: int = 20_000
    max_inventory_directories: int = 5_000
    max_inventory_path_length: int = 512
    max_manifest_bytes: int = 1_048_576
    max_text_read_bytes: int = 262_144
    binary_sample_bytes: int = 8_192
    max_analysis_warnings: int = 200
    max_json_nesting_depth: int = 32
    max_manifest_nodes: int = 50_000
    max_technology_findings: int = 100
    max_technology_evidence_per_finding: int = 20
    max_entry_points: int = 100
    source_parse_timeout_seconds: int = 30
    max_source_file_bytes: int = 524_288
    max_structure_files: int = 5_000
    max_source_symbols: int = 20_000
    max_source_imports: int = 20_000
    max_symbols_per_file: int = 500
    max_imports_per_file: int = 500
    max_imported_names_per_import: int = 100
    max_structure_warnings: int = 500
    quality_analysis_timeout_seconds: int = 15
    max_quality_findings: int = 500
    max_quality_related_paths: int = 20
    max_quality_evidence_items: int = 20
    max_document_read_bytes: int = 262_144
    scoring_timeout_seconds: int = 5
    max_applied_scoring_rules: int = 200
    max_scoring_warnings: int = 100
    max_result_bytes: int = 2_097_152

    @model_validator(mode="after")
    def validate_acquisition_settings(self) -> "Settings":
        """Reject unsafe or internally inconsistent acquisition limits."""
        frontend_origin = urlsplit(self.frontend_origin)
        if (
            frontend_origin.scheme not in {"http", "https"}
            or not frontend_origin.hostname
            or frontend_origin.username
            or frontend_origin.password
            or frontend_origin.path not in {"", "/"}
            or frontend_origin.query
            or frontend_origin.fragment
        ):
            raise ValueError("frontend origin must be an HTTP origin")
        if not 0 < self.readiness_timeout_seconds <= 30:
            raise ValueError("readiness timeout must be between 0 and 30 seconds")
        if self.environment == "production":
            database = urlsplit(self.database_url)
            redis = urlsplit(self.redis_url)
            local_hosts = {"localhost", "127.0.0.1", "::1"}
            if self.debug:
                raise ValueError("debug must be disabled in production")
            if frontend_origin.scheme != "https":
                raise ValueError("frontend origin must use HTTPS in production")
            if database.scheme != "postgresql+asyncpg" or not database.hostname:
                raise ValueError("production database URL must use postgresql+asyncpg")
            if redis.scheme not in {"redis", "rediss"} or not redis.hostname:
                raise ValueError("production Redis URL must use redis or rediss")
            if database.hostname in local_hosts or redis.hostname in local_hosts:
                raise ValueError("production dependency URLs cannot use loopback hosts")
        if self.broker_visibility_timeout_seconds <= 0:
            raise ValueError("broker visibility timeout must be positive")
        positive_limits = (
            self.acquisition_timeout_seconds,
            self.max_repository_bytes,
            self.max_workspace_bytes,
            self.max_file_count,
            self.max_file_bytes,
            self.max_path_length,
            self.max_path_depth,
        )
        if any(limit <= 0 for limit in positive_limits):
            raise ValueError("acquisition limits must be positive")
        if self.max_file_bytes > self.max_repository_bytes:
            raise ValueError("max file bytes cannot exceed max repository bytes")
        if self.max_repository_bytes > self.max_workspace_bytes:
            raise ValueError("max repository bytes cannot exceed max workspace bytes")
        if not self.workspace_root.is_absolute():
            raise ValueError("workspace root must be an absolute path")

        inventory_limits = (
            self.inventory_timeout_seconds,
            self.max_inventory_entries,
            self.max_inventory_directories,
            self.max_inventory_path_length,
            self.max_manifest_bytes,
            self.max_text_read_bytes,
            self.binary_sample_bytes,
            self.max_analysis_warnings,
            self.max_json_nesting_depth,
            self.max_manifest_nodes,
            self.max_technology_findings,
            self.max_technology_evidence_per_finding,
            self.max_entry_points,
        )
        if any(limit <= 0 for limit in inventory_limits):
            raise ValueError("inventory limits must be positive")
        if self.max_inventory_entries > self.max_file_count:
            raise ValueError("inventory entry limit cannot exceed acquisition entry limit")
        if self.max_inventory_directories > self.max_inventory_entries:
            raise ValueError("inventory directory limit cannot exceed inventory entry limit")
        if self.max_inventory_path_length > self.max_path_length:
            raise ValueError("inventory path limit cannot exceed acquisition path limit")
        if self.max_manifest_bytes > self.max_file_bytes:
            raise ValueError("manifest read limit cannot exceed acquisition file limit")
        if self.max_text_read_bytes > self.max_file_bytes:
            raise ValueError("text read limit cannot exceed acquisition file limit")
        if self.binary_sample_bytes > self.max_text_read_bytes:
            raise ValueError("binary sample limit cannot exceed text read limit")

        structure_limits = (
            self.source_parse_timeout_seconds,
            self.max_source_file_bytes,
            self.max_structure_files,
            self.max_source_symbols,
            self.max_source_imports,
            self.max_symbols_per_file,
            self.max_imports_per_file,
            self.max_imported_names_per_import,
            self.max_structure_warnings,
        )
        if any(limit <= 0 for limit in structure_limits):
            raise ValueError("source structure limits must be positive")
        if self.max_source_file_bytes > self.max_file_bytes:
            raise ValueError("source parse file limit cannot exceed acquisition file limit")
        if self.max_structure_files > self.max_inventory_entries:
            raise ValueError("structure file limit cannot exceed inventory entry limit")
        if self.max_symbols_per_file > self.max_source_symbols:
            raise ValueError("per-file symbol limit cannot exceed total symbol limit")
        if self.max_imports_per_file > self.max_source_imports:
            raise ValueError("per-file import limit cannot exceed total import limit")

        quality_limits = (
            self.quality_analysis_timeout_seconds,
            self.max_quality_findings,
            self.max_quality_related_paths,
            self.max_quality_evidence_items,
            self.max_document_read_bytes,
        )
        if any(limit <= 0 for limit in quality_limits):
            raise ValueError("quality analysis limits must be positive")
        if self.max_document_read_bytes > self.max_file_bytes:
            raise ValueError("quality document read limit cannot exceed acquisition file limit")
        scoring_limits = (
            self.scoring_timeout_seconds,
            self.max_applied_scoring_rules,
            self.max_scoring_warnings,
        )
        if any(limit <= 0 for limit in scoring_limits):
            raise ValueError("scoring limits must be positive")
        if self.max_result_bytes <= 0:
            raise ValueError("result byte limit must be positive")
        return self

    def acquisition_limits(self) -> AcquisitionLimits:
        """Return the immutable limit contract used by acquisition services."""
        return AcquisitionLimits(
            timeout_seconds=self.acquisition_timeout_seconds,
            max_repository_bytes=self.max_repository_bytes,
            max_workspace_bytes=self.max_workspace_bytes,
            max_file_count=self.max_file_count,
            max_file_bytes=self.max_file_bytes,
            max_path_length=self.max_path_length,
            max_path_depth=self.max_path_depth,
        )

    def inventory_limits(self) -> InventoryLimits:
        """Return the immutable limits used by repository inventory services."""
        return InventoryLimits(
            timeout_seconds=self.inventory_timeout_seconds,
            max_entries=self.max_inventory_entries,
            max_directories=self.max_inventory_directories,
            max_path_length=self.max_inventory_path_length,
            max_manifest_bytes=self.max_manifest_bytes,
            max_text_read_bytes=self.max_text_read_bytes,
            binary_sample_bytes=self.binary_sample_bytes,
            max_warnings=self.max_analysis_warnings,
            max_json_nesting_depth=self.max_json_nesting_depth,
            max_manifest_nodes=self.max_manifest_nodes,
            max_technology_findings=self.max_technology_findings,
            max_technology_evidence_per_finding=self.max_technology_evidence_per_finding,
            max_entry_points=self.max_entry_points,
        )

    def source_structure_limits(self) -> SourceStructureLimits:
        """Return the immutable limits used by source-structure analysis."""
        return SourceStructureLimits(
            timeout_seconds=self.source_parse_timeout_seconds,
            max_source_file_bytes=self.max_source_file_bytes,
            max_structure_files=self.max_structure_files,
            max_source_symbols=self.max_source_symbols,
            max_source_imports=self.max_source_imports,
            max_symbols_per_file=self.max_symbols_per_file,
            max_imports_per_file=self.max_imports_per_file,
            max_imported_names_per_import=self.max_imported_names_per_import,
            max_warnings=self.max_structure_warnings,
        )

    def quality_limits(self) -> QualityLimits:
        """Return the immutable limits used by repository-quality analysis."""
        return QualityLimits(
            timeout_seconds=self.quality_analysis_timeout_seconds,
            max_findings=self.max_quality_findings,
            max_related_paths=self.max_quality_related_paths,
            max_evidence_items=self.max_quality_evidence_items,
            max_document_read_bytes=self.max_document_read_bytes,
        )

    def scoring_limits(self) -> ScoringLimits:
        """Return the immutable limits used by repository health scoring."""
        return ScoringLimits(
            timeout_seconds=self.scoring_timeout_seconds,
            max_applied_rules=self.max_applied_scoring_rules,
            max_warnings=self.max_scoring_warnings,
        )


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance."""
    return Settings()
