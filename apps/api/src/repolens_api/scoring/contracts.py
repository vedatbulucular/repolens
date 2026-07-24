"""Immutable contracts for deterministic repository health scoring."""

from dataclasses import dataclass
from enum import StrEnum

from repolens_api.quality_findings.contracts import (
    QualityCategory,
    QualityFindingCode,
)


class HealthBand(StrEnum):
    """Stable overall-score bands."""

    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    NEEDS_ATTENTION = "needs_attention"
    POOR = "poor"


class ConfidenceLevel(StrEnum):
    """Deterministic score-data confidence levels."""

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ScoringExplanationCode(StrEnum):
    """Stable explanations for applied penalty rules."""

    README_MISSING = "readme_missing_penalty"
    README_TOO_SMALL = "readme_too_small_penalty"
    README_INSTALLATION_MISSING = "readme_installation_missing_penalty"
    README_USAGE_MISSING = "readme_usage_missing_penalty"
    README_TESTING_MISSING = "readme_testing_missing_penalty"
    TESTS_MISSING = "tests_missing_penalty"
    TESTS_SPARSE = "tests_sparse_penalty"
    EXAMPLE_ONLY_TESTS = "example_only_tests_penalty"
    TEST_CI_INTEGRATION_MISSING = "test_ci_integration_missing_penalty"
    LICENSE_MISSING = "license_missing_penalty"
    CONTRIBUTING_MISSING = "contributing_missing_penalty"
    CI_MISSING = "ci_missing_penalty"
    CI_QUALITY_CHECKS_MISSING = "ci_quality_checks_missing_penalty"
    OVERSIZED_SOURCE_FILE = "oversized_source_file_penalty"
    SYMBOL_DENSE_FILE = "symbol_dense_file_penalty"
    IMPORT_DENSE_FILE = "import_dense_file_penalty"
    METHOD_DENSE_FILE = "method_dense_file_penalty"
    SOURCE_CONCENTRATION_HIGH = "source_concentration_high_penalty"
    SOURCE_PARSE_ERRORS_PRESENT = "source_parse_errors_present_penalty"
    STRUCTURE_WARNINGS_HIGH = "structure_warnings_high_penalty"
    ROOT_FILE_DENSITY_HIGH = "root_file_density_high_penalty"
    ENTRY_POINT_MISSING = "entry_point_missing_penalty"
    LOCKFILE_MISSING = "lockfile_missing_penalty"


class CategorySummaryCode(StrEnum):
    """Stable category-level score summaries."""

    NO_PENALTIES = "no_penalties"
    LIMITED_PENALTIES = "limited_penalties"
    SUBSTANTIAL_PENALTIES = "substantial_penalties"
    CRITICAL_PENALTIES = "critical_penalties"


class ScoringWarningCode(StrEnum):
    """Safe non-fatal scoring warning codes."""

    UNKNOWN_SCORING_FINDING = "unknown_scoring_finding"
    SCORING_RULE_OCCURRENCES_CAPPED = "scoring_rule_occurrences_capped"
    SCORING_INPUT_DEDUPLICATED = "scoring_input_deduplicated"
    SCORING_CONFIDENCE_REDUCED = "scoring_confidence_reduced"
    SCORING_WARNING_LIMIT_REACHED = "scoring_warning_limit_reached"


SCORING_WARNING_MESSAGES: dict[ScoringWarningCode, str] = {
    ScoringWarningCode.UNKNOWN_SCORING_FINDING: (
        "A quality finding has no approved scoring rule and was not scored."
    ),
    ScoringWarningCode.SCORING_RULE_OCCURRENCES_CAPPED: (
        "Additional occurrences of a scoring rule did not affect the score."
    ),
    ScoringWarningCode.SCORING_INPUT_DEDUPLICATED: (
        "Duplicate quality findings were excluded from scoring."
    ),
    ScoringWarningCode.SCORING_CONFIDENCE_REDUCED: (
        "The score confidence was reduced because analysis coverage is limited."
    ),
    ScoringWarningCode.SCORING_WARNING_LIMIT_REACHED: ("Additional scoring warnings were omitted."),
}


@dataclass(frozen=True, slots=True)
class ScoringLimits:
    """Resource limits for one scoring pass."""

    timeout_seconds: int
    max_applied_rules: int
    max_warnings: int


@dataclass(frozen=True, slots=True)
class PenaltyRule:
    """One approved finding-code-specific scoring rule."""

    finding_code: QualityFindingCode
    category: QualityCategory
    penalty_points: int
    maximum_occurrences: int
    explanation_code: ScoringExplanationCode | None


@dataclass(frozen=True, slots=True)
class CategoryWeight:
    """One category's integer overall-score weight."""

    category: QualityCategory
    weight: int


@dataclass(frozen=True, slots=True)
class HealthBandPolicy:
    """One inclusive health-band range and fixed message."""

    band: HealthBand
    minimum_score: int
    maximum_score: int
    message: str


@dataclass(frozen=True, slots=True)
class ScoringPolicy:
    """Complete immutable scoring policy."""

    category_weights: tuple[CategoryWeight, ...]
    penalty_rules: tuple[PenaltyRule, ...]
    health_bands: tuple[HealthBandPolicy, ...]


@dataclass(frozen=True, slots=True)
class AppliedScoringRule:
    """One finding rule applied to a category score."""

    finding_code: QualityFindingCode
    category: QualityCategory
    occurrence_count: int
    scored_occurrence_count: int
    penalty_per_occurrence: int
    total_penalty: int
    explanation_code: ScoringExplanationCode


@dataclass(frozen=True, slots=True)
class CategoryScore:
    """One explainable bounded category score."""

    category: QualityCategory
    score: int
    weight: int
    weighted_contribution: int
    penalty_total: int
    improvement_finding_count: int
    positive_signal_count: int
    applied_rules: tuple[AppliedScoringRule, ...]
    summary_code: CategorySummaryCode


@dataclass(frozen=True, slots=True)
class ScoreCoverage:
    """Typed summary of the data available to scoring."""

    inventory_available: bool
    code_structure_available: bool
    quality_findings_available: bool
    parsed_source_file_count: int
    parse_error_file_count: int
    quality_warning_count: int
    scoring_warning_count: int
    evaluated_category_count: int


@dataclass(frozen=True, slots=True)
class ScoringWarning:
    """A fixed safe warning without paths or payload text."""

    code: ScoringWarningCode
    finding_code: QualityFindingCode | None
    category: QualityCategory | None
    message: str


@dataclass(frozen=True, slots=True)
class RepositoryHealthScore:
    """Complete deterministic repository health score."""

    overall_score: int
    health_band: HealthBand
    health_band_message: str
    confidence: ConfidenceLevel
    category_scores: tuple[CategoryScore, ...]
    coverage: ScoreCoverage
    total_penalty_points: int
    total_positive_signal_count: int
    warnings: tuple[ScoringWarning, ...]
