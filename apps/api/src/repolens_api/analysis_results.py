"""Explicit deterministic serialization for safe inventory results."""

import json
import math
import unicodedata
from collections import Counter
from dataclasses import dataclass
from enum import StrEnum
from pathlib import PurePosixPath, PureWindowsPath

from repolens_api.code_structure.contracts import (
    SOURCE_STRUCTURE_WARNING_MESSAGES,
    CodeStructureResult,
    SourceStructureWarningCode,
)
from repolens_api.inventory.contracts import InventoryResult
from repolens_api.quality_findings.contracts import (
    QUALITY_WARNING_MESSAGES,
    QualityCategory,
    QualityFinding,
    QualityFindingsResult,
    QualitySeverity,
    QualityWarning,
)
from repolens_api.quality_findings.policy import FINDING_TEXTS, POSITIVE_FINDING_CODES
from repolens_api.scoring.contracts import (
    SCORING_WARNING_MESSAGES,
    RepositoryHealthScore,
)
from repolens_api.scoring.policy import (
    DEFAULT_SCORING_POLICY,
    HEALTH_BAND_MESSAGES,
    WEIGHT_TOTAL,
)
from repolens_api.scoring.rules import (
    category_summary_code,
    health_band_for_score,
    round_half_up,
)

ANALYSIS_RESULT_SCHEMA_VERSION = 4
QUALITY_FINDINGS_SCHEMA_VERSION = 3
SOURCE_STRUCTURE_SCHEMA_VERSION = 2
LEGACY_INVENTORY_SCHEMA_VERSION = 1
SUPPORTED_RESULT_SCHEMA_VERSIONS = frozenset(
    {
        LEGACY_INVENTORY_SCHEMA_VERSION,
        SOURCE_STRUCTURE_SCHEMA_VERSION,
        QUALITY_FINDINGS_SCHEMA_VERSION,
        ANALYSIS_RESULT_SCHEMA_VERSION,
    }
)


class AnalysisResultErrorCode(StrEnum):
    """Safe result preparation failure classifications."""

    RESULT_SERIALIZATION_FAILED = "result_serialization_failed"
    RESULT_TOO_LARGE = "result_too_large"
    RESULT_PERSISTENCE_FAILED = "result_persistence_failed"


class AnalysisResultSerializationError(Exception):
    """Sanitized serialization failure without payload detail."""

    def __init__(self, code: AnalysisResultErrorCode) -> None:
        self.code = code
        self.public_message = (
            "The analysis result exceeds the allowed size."
            if code is AnalysisResultErrorCode.RESULT_TOO_LARGE
            else "The analysis result could not be serialized safely."
        )
        super().__init__(self.public_message)


class AnalysisResultPersistenceError(Exception):
    """Sanitized non-database persistence failure."""

    code = AnalysisResultErrorCode.RESULT_PERSISTENCE_FAILED
    public_message = "The analysis result could not be persisted."

    def __init__(self) -> None:
        super().__init__(self.public_message)


@dataclass(frozen=True, slots=True)
class SerializedInventoryResult:
    """One validated payload and its canonical UTF-8 representation."""

    schema_version: int
    payload: dict[str, object]
    json_bytes: bytes


@dataclass(frozen=True, slots=True)
class AnalysisOutput:
    """Version 2 worker output combining inventory and source structure."""

    schema_version: int
    inventory: InventoryResult
    code_structure: CodeStructureResult


@dataclass(frozen=True, slots=True)
class QualityAnalysisOutput:
    """Version 3 worker output including deterministic quality findings."""

    schema_version: int
    inventory: InventoryResult
    code_structure: CodeStructureResult
    quality_findings: QualityFindingsResult


@dataclass(frozen=True, slots=True)
class ScoredAnalysisOutput:
    """Version 4 worker output including deterministic health scoring."""

    schema_version: int
    inventory: InventoryResult
    code_structure: CodeStructureResult
    quality_findings: QualityFindingsResult
    health_score: RepositoryHealthScore


type PersistableAnalysisResult = (
    InventoryResult | AnalysisOutput | QualityAnalysisOutput | ScoredAnalysisOutput
)


def serialize_inventory_result(result: PersistableAnalysisResult) -> dict[str, object]:
    """Convert an inventory result to an explicit JSON-compatible payload."""
    try:
        if (
            (
                isinstance(result, AnalysisOutput)
                and result.schema_version != SOURCE_STRUCTURE_SCHEMA_VERSION
            )
            or (
                isinstance(result, QualityAnalysisOutput)
                and result.schema_version != QUALITY_FINDINGS_SCHEMA_VERSION
            )
            or (
                isinstance(result, ScoredAnalysisOutput)
                and result.schema_version != ANALYSIS_RESULT_SCHEMA_VERSION
            )
            or (
                isinstance(result, InventoryResult)
                and result.schema_version != LEGACY_INVENTORY_SCHEMA_VERSION
            )
        ):
            raise AnalysisResultSerializationError(
                AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED
            )
        inventory = (
            result.inventory
            if isinstance(
                result,
                (AnalysisOutput, QualityAnalysisOutput, ScoredAnalysisOutput),
            )
            else result
        )
        payload: dict[str, object] = {
            "repository_summary": {
                "regular_file_count": inventory.repository_summary.regular_file_count,
                "analyzed_directory_count": inventory.repository_summary.analyzed_directory_count,
                "total_file_bytes": inventory.repository_summary.total_file_bytes,
                "max_directory_depth": inventory.repository_summary.max_directory_depth,
                "top_level_directories": [
                    _relative_path(path)
                    for path in inventory.repository_summary.top_level_directories
                ],
                "directories_by_file_count": [
                    {
                        "relative_path": _relative_path(item.relative_path),
                        "file_count": item.file_count,
                    }
                    for item in inventory.repository_summary.directories_by_file_count
                ],
                "ignored_directory_count": inventory.repository_summary.ignored_directory_count,
                "binary_file_count": inventory.repository_summary.binary_file_count,
                "unreadable_file_count": inventory.repository_summary.unreadable_file_count,
                "skipped_content_file_count": (
                    inventory.repository_summary.skipped_content_file_count
                ),
                "sensitive_file_count": inventory.repository_summary.sensitive_file_count,
            },
            "languages": [
                {
                    "name": item.name,
                    "file_count": item.file_count,
                    "total_bytes": item.total_bytes,
                    "percentage": item.percentage,
                }
                for item in inventory.languages
            ],
            "important_files": [
                {
                    "kind": item.kind,
                    "count": item.count,
                    "paths": [_relative_path(path) for path in item.paths],
                    "truncated": item.truncated,
                }
                for item in inventory.important_files
            ],
            "technologies": [
                {
                    "name": item.name,
                    "category": item.category,
                    "confidence": item.confidence.value,
                    "evidence": [
                        {
                            "evidence_type": evidence.evidence_type,
                            "relative_path": _relative_path(evidence.relative_path),
                        }
                        for evidence in item.evidence
                    ],
                    "evidence_truncated": item.evidence_truncated,
                }
                for item in inventory.technologies
            ],
            "entry_points": [
                {
                    "kind": item.kind,
                    "relative_path": _relative_path(item.relative_path),
                    "confidence": item.confidence.value,
                    "evidence_type": item.evidence_type,
                }
                for item in inventory.entry_points
            ],
            "warnings": [
                {
                    "code": item.code.value,
                    "relative_path": (
                        _relative_path(item.relative_path)
                        if item.relative_path is not None
                        else None
                    ),
                    "message": item.message,
                }
                for item in inventory.warnings
            ],
        }
        if isinstance(
            result,
            (AnalysisOutput, QualityAnalysisOutput, ScoredAnalysisOutput),
        ):
            payload["code_structure"] = _serialize_code_structure(result.code_structure)
        if isinstance(result, (QualityAnalysisOutput, ScoredAnalysisOutput)):
            payload["quality_findings"] = _serialize_quality_findings(result.quality_findings)
        if isinstance(result, ScoredAnalysisOutput):
            coverage = result.health_score.coverage
            applied_codes = {
                applied.finding_code
                for category in result.health_score.category_scores
                for applied in category.applied_rules
            }
            quality_codes = {finding.code for finding in result.quality_findings.findings}
            if (
                coverage.parsed_source_file_count != result.code_structure.summary.parsed_file_count
                or coverage.parse_error_file_count
                != result.code_structure.summary.parse_error_file_count
                or coverage.quality_warning_count != len(result.quality_findings.warnings)
                or not applied_codes <= quality_codes
                or result.health_score.total_positive_signal_count
                > result.quality_findings.summary.positive_signal_count
                or sum(
                    item.improvement_finding_count for item in result.health_score.category_scores
                )
                > result.quality_findings.summary.improvement_finding_count
            ):
                raise AnalysisResultSerializationError(
                    AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED
                )
            payload["health_score"] = _serialize_health_score(result.health_score)
        _validate_json_value(payload)
    except AnalysisResultSerializationError:
        raise
    except (AttributeError, OverflowError, TypeError, ValueError):
        raise AnalysisResultSerializationError(
            AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED
        ) from None
    return payload


def deterministic_json_bytes(payload: dict[str, object]) -> bytes:
    """Return canonical JSON bytes after rejecting unsupported values."""
    try:
        _validate_json_value(payload)
        serialized = json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        return serialized.encode("utf-8", errors="strict")
    except AnalysisResultSerializationError:
        raise
    except (OverflowError, TypeError, UnicodeEncodeError, ValueError):
        raise AnalysisResultSerializationError(
            AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED
        ) from None


def prepare_inventory_result(
    result: PersistableAnalysisResult,
    *,
    max_result_bytes: int,
) -> SerializedInventoryResult:
    """Serialize and enforce the all-or-nothing persisted result size limit."""
    if (
        isinstance(result.schema_version, bool)
        or not isinstance(result.schema_version, int)
        or result.schema_version not in SUPPORTED_RESULT_SCHEMA_VERSIONS
        or max_result_bytes <= 0
    ):
        raise AnalysisResultSerializationError(AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED)
    payload = serialize_inventory_result(result)
    json_bytes = deterministic_json_bytes(payload)
    if len(json_bytes) > max_result_bytes:
        raise AnalysisResultSerializationError(AnalysisResultErrorCode.RESULT_TOO_LARGE)
    return SerializedInventoryResult(
        schema_version=result.schema_version,
        payload=payload,
        json_bytes=json_bytes,
    )


def _serialize_quality_findings(result: QualityFindingsResult) -> dict[str, object]:
    findings = [_serialize_quality_finding(item) for item in result.findings]
    warnings = [_serialize_quality_warning(item) for item in result.warnings]
    category_counts = {item.category: item.count for item in result.summary.category_counts}
    actual_category_counts = Counter(item.category for item in result.findings)
    actual_positive_count = sum(item.code in POSITIVE_FINDING_CODES for item in result.findings)
    if (
        len(category_counts) != len(result.summary.category_counts)
        or any(
            isinstance(value, bool) or not isinstance(value, int) or value < 0
            for value in (
                result.summary.total_finding_count,
                result.summary.high_count,
                result.summary.medium_count,
                result.summary.low_count,
                result.summary.info_count,
                result.summary.positive_signal_count,
                result.summary.improvement_finding_count,
                *category_counts.values(),
            )
        )
        or result.summary.total_finding_count != len(result.findings)
        or category_counts != actual_category_counts
        or result.summary.high_count
        != sum(item.severity is QualitySeverity.HIGH for item in result.findings)
        or result.summary.medium_count
        != sum(item.severity is QualitySeverity.MEDIUM for item in result.findings)
        or result.summary.low_count
        != sum(item.severity is QualitySeverity.LOW for item in result.findings)
        or result.summary.info_count
        != sum(item.severity is QualitySeverity.INFO for item in result.findings)
        or result.summary.positive_signal_count != actual_positive_count
        or result.summary.improvement_finding_count != len(result.findings) - actual_positive_count
    ):
        raise AnalysisResultSerializationError(AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED)
    return {
        "summary": {
            "total_finding_count": result.summary.total_finding_count,
            "high_count": result.summary.high_count,
            "medium_count": result.summary.medium_count,
            "low_count": result.summary.low_count,
            "info_count": result.summary.info_count,
            "category_counts": [
                {"category": category.value, "count": category_counts[category]}
                for category in QualityCategory
                if category in category_counts
            ],
            "positive_signal_count": result.summary.positive_signal_count,
            "improvement_finding_count": result.summary.improvement_finding_count,
        },
        "findings": findings,
        "warnings": warnings,
    }


def _serialize_quality_finding(finding: QualityFinding) -> dict[str, object]:
    expected = FINDING_TEXTS.get(finding.code)
    if (
        expected is None
        or finding.category is not expected.category
        or finding.severity is not expected.severity
        or finding.title != expected.title
        or finding.message != expected.message
        or finding.recommendation != expected.recommendation
    ):
        raise AnalysisResultSerializationError(AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED)
    return {
        "code": finding.code.value,
        "category": finding.category.value,
        "severity": finding.severity.value,
        "title": _safe_text(finding.title),
        "message": _safe_text(finding.message, maximum=1_024),
        "recommendation": _safe_text(finding.recommendation, maximum=1_024),
        "evidence": [
            {
                "kind": item.kind.value,
                "value": _nonnegative_integer(item.value),
            }
            for item in finding.evidence
        ],
        "related_paths": [_relative_path(path) for path in finding.related_paths],
    }


def _serialize_quality_warning(warning: QualityWarning) -> dict[str, object]:
    if QUALITY_WARNING_MESSAGES.get(warning.code) != warning.message:
        raise AnalysisResultSerializationError(AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED)
    return {
        "code": warning.code.value,
        "relative_path": (
            _relative_path(warning.relative_path) if warning.relative_path is not None else None
        ),
        "message": _safe_text(warning.message, maximum=1_024),
    }


def _serialize_health_score(result: RepositoryHealthScore) -> dict[str, object]:
    weights = {item.category: item.weight for item in DEFAULT_SCORING_POLICY.category_weights}
    penalty_rules = {item.finding_code: item for item in DEFAULT_SCORING_POLICY.penalty_rules}
    category_scores = {item.category: item for item in result.category_scores}
    if len(category_scores) != len(result.category_scores) or set(category_scores) != set(
        QualityCategory
    ):
        raise AnalysisResultSerializationError(AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED)

    serialized_categories: list[dict[str, object]] = []
    for category in QualityCategory:
        item = category_scores[category]
        applied_rules: list[dict[str, object]] = []
        for applied in item.applied_rules:
            policy_rule = penalty_rules.get(applied.finding_code)
            if (
                policy_rule is None
                or applied.category is not category
                or policy_rule.category is not category
                or policy_rule.explanation_code is None
                or applied.explanation_code is not policy_rule.explanation_code
                or applied.penalty_per_occurrence != policy_rule.penalty_points
                or _nonnegative_integer(applied.occurrence_count) == 0
                or _nonnegative_integer(applied.scored_occurrence_count) == 0
                or applied.scored_occurrence_count > applied.occurrence_count
                or applied.scored_occurrence_count > policy_rule.maximum_occurrences
                or applied.total_penalty
                != applied.scored_occurrence_count * applied.penalty_per_occurrence
            ):
                raise AnalysisResultSerializationError(
                    AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED
                )
            applied_rules.append(
                {
                    "finding_code": applied.finding_code.value,
                    "category": applied.category.value,
                    "occurrence_count": applied.occurrence_count,
                    "scored_occurrence_count": applied.scored_occurrence_count,
                    "penalty_per_occurrence": applied.penalty_per_occurrence,
                    "total_penalty": applied.total_penalty,
                    "explanation_code": applied.explanation_code.value,
                }
            )
        expected_penalty = min(
            100,
            sum(rule.total_penalty for rule in item.applied_rules),
        )
        if (
            _bounded_score(item.score) != item.score
            or item.weight != weights[category]
            or item.weight <= 0
            or item.weighted_contribution != round_half_up(item.score * item.weight, WEIGHT_TOTAL)
            or item.penalty_total != expected_penalty
            or item.score != 100 - item.penalty_total
            or item.summary_code is not category_summary_code(item.penalty_total)
        ):
            raise AnalysisResultSerializationError(
                AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED
            )
        serialized_categories.append(
            {
                "category": category.value,
                "score": item.score,
                "weight": item.weight,
                "weighted_contribution": item.weighted_contribution,
                "penalty_total": item.penalty_total,
                "improvement_finding_count": _nonnegative_integer(item.improvement_finding_count),
                "positive_signal_count": _nonnegative_integer(item.positive_signal_count),
                "applied_rules": applied_rules,
                "summary_code": item.summary_code.value,
            }
        )

    expected_overall = round_half_up(
        sum(item.score * item.weight for item in result.category_scores),
        WEIGHT_TOTAL,
    )
    band = health_band_for_score(
        expected_overall,
        DEFAULT_SCORING_POLICY.health_bands,
    )
    coverage_values = (
        result.coverage.parsed_source_file_count,
        result.coverage.parse_error_file_count,
        result.coverage.quality_warning_count,
        result.coverage.scoring_warning_count,
        result.coverage.evaluated_category_count,
    )
    if (
        _bounded_score(result.overall_score) != result.overall_score
        or result.overall_score != expected_overall
        or result.health_band is not band.band
        or result.health_band_message != HEALTH_BAND_MESSAGES[result.health_band]
        or result.total_penalty_points != sum(item.penalty_total for item in result.category_scores)
        or result.total_positive_signal_count
        != sum(item.positive_signal_count for item in result.category_scores)
        or any(_nonnegative_integer(value) != value for value in coverage_values)
        or result.coverage.evaluated_category_count != len(QualityCategory)
        or result.coverage.scoring_warning_count != len(result.warnings)
        or not all(
            isinstance(value, bool)
            for value in (
                result.coverage.inventory_available,
                result.coverage.code_structure_available,
                result.coverage.quality_findings_available,
            )
        )
        or not all(
            (
                result.coverage.inventory_available,
                result.coverage.code_structure_available,
                result.coverage.quality_findings_available,
            )
        )
    ):
        raise AnalysisResultSerializationError(AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED)

    warnings: list[dict[str, object]] = []
    warning_keys: set[tuple[str, str, str]] = set()
    for warning in result.warnings:
        if SCORING_WARNING_MESSAGES.get(warning.code) != warning.message:
            raise AnalysisResultSerializationError(
                AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED
            )
        key = (
            warning.code.value,
            warning.finding_code.value if warning.finding_code else "",
            warning.category.value if warning.category else "",
        )
        if key in warning_keys:
            raise AnalysisResultSerializationError(
                AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED
            )
        warning_keys.add(key)
        warnings.append(
            {
                "code": warning.code.value,
                "finding_code": (
                    warning.finding_code.value if warning.finding_code is not None else None
                ),
                "category": (warning.category.value if warning.category is not None else None),
                "message": _safe_text(warning.message, maximum=1_024),
            }
        )

    return {
        "overall_score": result.overall_score,
        "health_band": result.health_band.value,
        "health_band_message": _safe_text(
            result.health_band_message,
            maximum=1_024,
        ),
        "confidence": result.confidence.value,
        "category_scores": serialized_categories,
        "coverage": {
            "inventory_available": result.coverage.inventory_available,
            "code_structure_available": result.coverage.code_structure_available,
            "quality_findings_available": result.coverage.quality_findings_available,
            "parsed_source_file_count": result.coverage.parsed_source_file_count,
            "parse_error_file_count": result.coverage.parse_error_file_count,
            "quality_warning_count": result.coverage.quality_warning_count,
            "scoring_warning_count": result.coverage.scoring_warning_count,
            "evaluated_category_count": result.coverage.evaluated_category_count,
        },
        "total_penalty_points": _nonnegative_integer(result.total_penalty_points),
        "total_positive_signal_count": _nonnegative_integer(result.total_positive_signal_count),
        "warnings": warnings,
    }


def _nonnegative_integer(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise AnalysisResultSerializationError(AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED)
    return value


def _bounded_score(value: int) -> int:
    value = _nonnegative_integer(value)
    if value > 100:
        raise AnalysisResultSerializationError(AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED)
    return value


def _serialize_code_structure(result: CodeStructureResult) -> dict[str, object]:
    return {
        "summary": {
            "supported_source_file_count": result.summary.supported_source_file_count,
            "parsed_file_count": result.summary.parsed_file_count,
            "skipped_file_count": result.summary.skipped_file_count,
            "parse_error_file_count": result.summary.parse_error_file_count,
            "total_symbol_count": result.summary.total_symbol_count,
            "total_function_count": result.summary.total_function_count,
            "total_class_count": result.summary.total_class_count,
            "total_method_count": result.summary.total_method_count,
            "total_import_count": result.summary.total_import_count,
            "language_file_counts": [
                {
                    "language": _safe_text(item.language),
                    "file_count": item.file_count,
                }
                for item in result.summary.language_file_counts
            ],
        },
        "files": [
            {
                "relative_path": _relative_path(item.relative_path),
                "language": _safe_text(item.language),
                "category": item.category.value,
                "line_count": item.line_count,
                "symbol_count": item.symbol_count,
                "import_count": item.import_count,
                "class_count": item.class_count,
                "function_count": item.function_count,
                "method_count": item.method_count,
                "parse_status": item.parse_status.value,
                "has_syntax_errors": item.has_syntax_errors,
            }
            for item in result.files
        ],
        "symbols": [
            {
                "relative_path": _relative_path(item.relative_path),
                "language": _safe_text(item.language),
                "kind": item.kind.value,
                "name": _safe_text(item.name),
                "qualified_name": _safe_text(item.qualified_name, maximum=1_024),
                "start_line": item.start_line,
                "end_line": item.end_line,
                "parent_name": (
                    _safe_text(item.parent_name) if item.parent_name is not None else None
                ),
                "parameter_count": item.parameter_count,
                "is_exported": item.is_exported,
                "is_public": item.is_public,
            }
            for item in result.symbols
        ],
        "imports": [
            {
                "relative_path": _relative_path(item.relative_path),
                "language": _safe_text(item.language),
                "module": _safe_text(item.module, maximum=512),
                "imported_names": [_safe_text(name) for name in item.imported_names],
                "import_kind": item.import_kind.value,
                "is_relative": item.is_relative,
                "start_line": item.start_line,
            }
            for item in result.imports
        ],
        "warnings": [
            {
                "code": item.code.value,
                "relative_path": (
                    _relative_path(item.relative_path) if item.relative_path is not None else None
                ),
                "message": _safe_warning_message(item.code, item.message),
            }
            for item in result.warnings
        ],
    }


def _safe_warning_message(code: SourceStructureWarningCode, message: str) -> str:
    if SOURCE_STRUCTURE_WARNING_MESSAGES.get(code) != message:
        raise AnalysisResultSerializationError(AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED)
    return _safe_text(message)


def _relative_path(value: str) -> str:
    if not isinstance(value, str) or not value:
        raise AnalysisResultSerializationError(AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED)
    posix_path = PurePosixPath(value)
    windows_path = PureWindowsPath(value)
    if (
        posix_path.is_absolute()
        or windows_path.is_absolute()
        or "\\" in value
        or any(part in {"", ".", ".."} for part in posix_path.parts)
    ):
        raise AnalysisResultSerializationError(AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED)
    return value


def _safe_text(value: str, *, maximum: int = 255) -> str:
    if (
        not isinstance(value, str)
        or not value
        or len(value) > maximum
        or any(unicodedata.category(character).startswith("C") for character in value)
    ):
        raise AnalysisResultSerializationError(AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED)
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeEncodeError:
        raise AnalysisResultSerializationError(
            AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED
        ) from None
    return value


def _validate_json_value(value: object) -> None:
    if value is None or isinstance(value, (str, bool)):
        return
    if isinstance(value, int):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise AnalysisResultSerializationError(
                AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED
            )
        return
    if isinstance(value, list):
        for item in value:
            _validate_json_value(item)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise AnalysisResultSerializationError(
                    AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED
                )
            _validate_json_value(item)
        return
    raise AnalysisResultSerializationError(AnalysisResultErrorCode.RESULT_SERIALIZATION_FAILED)
