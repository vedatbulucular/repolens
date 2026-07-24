"""Versioned deterministic repository health-scoring policy."""

from repolens_api.quality_findings.contracts import (
    QualityCategory,
    QualityFindingCode,
)
from repolens_api.quality_findings.policy import POSITIVE_FINDING_CODES
from repolens_api.scoring.contracts import (
    CategoryWeight,
    HealthBand,
    HealthBandPolicy,
    PenaltyRule,
    ScoringExplanationCode,
    ScoringPolicy,
)

SCORING_POLICY_VERSION = 1
CATEGORY_STARTING_SCORE = 100
CATEGORY_MAXIMUM_PENALTY = 100
WEIGHT_TOTAL = 100

HIGH_CONFIDENCE_MAX_PARSE_ERROR_PER_MILLE = 100
MEDIUM_CONFIDENCE_MAX_PARSE_ERROR_PER_MILLE = 500
HIGH_CONFIDENCE_MAX_WARNING_COUNT = 2
MEDIUM_CONFIDENCE_MAX_WARNING_COUNT = 10

IMPROVEMENT_FINDING_CODES = frozenset(QualityFindingCode) - POSITIVE_FINDING_CODES


def _rule(
    finding_code: QualityFindingCode,
    category: QualityCategory,
    penalty_points: int,
    explanation_code: ScoringExplanationCode | None,
    *,
    maximum_occurrences: int = 1,
) -> PenaltyRule:
    return PenaltyRule(
        finding_code=finding_code,
        category=category,
        penalty_points=penalty_points,
        maximum_occurrences=maximum_occurrences,
        explanation_code=explanation_code,
    )


CATEGORY_WEIGHTS = (
    CategoryWeight(QualityCategory.DOCUMENTATION, 20),
    CategoryWeight(QualityCategory.TESTING, 20),
    CategoryWeight(QualityCategory.PROJECT_GOVERNANCE, 10),
    CategoryWeight(QualityCategory.AUTOMATION, 15),
    CategoryWeight(QualityCategory.MAINTAINABILITY, 20),
    CategoryWeight(QualityCategory.ONBOARDING, 15),
)

PENALTY_RULES = (
    _rule(
        QualityFindingCode.README_MISSING,
        QualityCategory.DOCUMENTATION,
        35,
        ScoringExplanationCode.README_MISSING,
    ),
    _rule(
        QualityFindingCode.README_TOO_SMALL,
        QualityCategory.DOCUMENTATION,
        15,
        ScoringExplanationCode.README_TOO_SMALL,
    ),
    _rule(
        QualityFindingCode.README_INSTALLATION_MISSING,
        QualityCategory.DOCUMENTATION,
        8,
        ScoringExplanationCode.README_INSTALLATION_MISSING,
    ),
    _rule(
        QualityFindingCode.README_USAGE_MISSING,
        QualityCategory.DOCUMENTATION,
        8,
        ScoringExplanationCode.README_USAGE_MISSING,
    ),
    _rule(
        QualityFindingCode.README_TESTING_MISSING,
        QualityCategory.DOCUMENTATION,
        6,
        ScoringExplanationCode.README_TESTING_MISSING,
    ),
    _rule(
        QualityFindingCode.TESTS_MISSING,
        QualityCategory.TESTING,
        35,
        ScoringExplanationCode.TESTS_MISSING,
    ),
    _rule(
        QualityFindingCode.TESTS_SPARSE,
        QualityCategory.TESTING,
        12,
        ScoringExplanationCode.TESTS_SPARSE,
    ),
    _rule(
        QualityFindingCode.MULTIPLE_TEST_FRAMEWORKS_PRESENT,
        QualityCategory.TESTING,
        0,
        None,
    ),
    _rule(
        QualityFindingCode.EXAMPLE_ONLY_TESTS,
        QualityCategory.TESTING,
        8,
        ScoringExplanationCode.EXAMPLE_ONLY_TESTS,
    ),
    _rule(
        QualityFindingCode.TEST_CI_INTEGRATION_MISSING,
        QualityCategory.TESTING,
        15,
        ScoringExplanationCode.TEST_CI_INTEGRATION_MISSING,
    ),
    _rule(
        QualityFindingCode.LICENSE_MISSING,
        QualityCategory.PROJECT_GOVERNANCE,
        15,
        ScoringExplanationCode.LICENSE_MISSING,
    ),
    _rule(
        QualityFindingCode.CONTRIBUTING_MISSING,
        QualityCategory.PROJECT_GOVERNANCE,
        6,
        ScoringExplanationCode.CONTRIBUTING_MISSING,
    ),
    _rule(
        QualityFindingCode.SECURITY_POLICY_MISSING,
        QualityCategory.PROJECT_GOVERNANCE,
        0,
        None,
    ),
    _rule(
        QualityFindingCode.CI_MISSING,
        QualityCategory.AUTOMATION,
        20,
        ScoringExplanationCode.CI_MISSING,
    ),
    _rule(
        QualityFindingCode.CI_QUALITY_CHECKS_MISSING,
        QualityCategory.AUTOMATION,
        12,
        ScoringExplanationCode.CI_QUALITY_CHECKS_MISSING,
    ),
    _rule(
        QualityFindingCode.OVERSIZED_SOURCE_FILE,
        QualityCategory.MAINTAINABILITY,
        4,
        ScoringExplanationCode.OVERSIZED_SOURCE_FILE,
        maximum_occurrences=5,
    ),
    _rule(
        QualityFindingCode.SYMBOL_DENSE_FILE,
        QualityCategory.MAINTAINABILITY,
        4,
        ScoringExplanationCode.SYMBOL_DENSE_FILE,
        maximum_occurrences=5,
    ),
    _rule(
        QualityFindingCode.IMPORT_DENSE_FILE,
        QualityCategory.MAINTAINABILITY,
        2,
        ScoringExplanationCode.IMPORT_DENSE_FILE,
        maximum_occurrences=5,
    ),
    _rule(
        QualityFindingCode.METHOD_DENSE_FILE,
        QualityCategory.MAINTAINABILITY,
        3,
        ScoringExplanationCode.METHOD_DENSE_FILE,
        maximum_occurrences=5,
    ),
    _rule(
        QualityFindingCode.SOURCE_CONCENTRATION_HIGH,
        QualityCategory.MAINTAINABILITY,
        15,
        ScoringExplanationCode.SOURCE_CONCENTRATION_HIGH,
    ),
    _rule(
        QualityFindingCode.SOURCE_PARSE_ERRORS_PRESENT,
        QualityCategory.MAINTAINABILITY,
        3,
        ScoringExplanationCode.SOURCE_PARSE_ERRORS_PRESENT,
        maximum_occurrences=10,
    ),
    _rule(
        QualityFindingCode.STRUCTURE_WARNINGS_HIGH,
        QualityCategory.MAINTAINABILITY,
        8,
        ScoringExplanationCode.STRUCTURE_WARNINGS_HIGH,
    ),
    _rule(
        QualityFindingCode.ROOT_FILE_DENSITY_HIGH,
        QualityCategory.MAINTAINABILITY,
        5,
        ScoringExplanationCode.ROOT_FILE_DENSITY_HIGH,
    ),
    _rule(
        QualityFindingCode.ENTRY_POINT_MISSING,
        QualityCategory.ONBOARDING,
        20,
        ScoringExplanationCode.ENTRY_POINT_MISSING,
    ),
    _rule(
        QualityFindingCode.LOCKFILE_MISSING,
        QualityCategory.ONBOARDING,
        10,
        ScoringExplanationCode.LOCKFILE_MISSING,
    ),
)

HEALTH_BANDS = (
    HealthBandPolicy(
        HealthBand.EXCELLENT,
        90,
        100,
        "Repository readiness signals are excellent within the analyzed scope.",
    ),
    HealthBandPolicy(
        HealthBand.GOOD,
        75,
        89,
        "Repository readiness signals are good with limited improvement areas.",
    ),
    HealthBandPolicy(
        HealthBand.FAIR,
        60,
        74,
        "Repository readiness signals are mixed and merit targeted improvements.",
    ),
    HealthBandPolicy(
        HealthBand.NEEDS_ATTENTION,
        40,
        59,
        "Repository readiness needs attention across several analyzed areas.",
    ),
    HealthBandPolicy(
        HealthBand.POOR,
        0,
        39,
        "Repository readiness has substantial gaps within the analyzed scope.",
    ),
)
HEALTH_BAND_MESSAGES = {item.band: item.message for item in HEALTH_BANDS}

DEFAULT_SCORING_POLICY = ScoringPolicy(
    category_weights=CATEGORY_WEIGHTS,
    penalty_rules=PENALTY_RULES,
    health_bands=HEALTH_BANDS,
)

REPEATABLE_FINDING_CODES = frozenset(
    {
        QualityFindingCode.OVERSIZED_SOURCE_FILE,
        QualityFindingCode.SYMBOL_DENSE_FILE,
        QualityFindingCode.IMPORT_DENSE_FILE,
        QualityFindingCode.METHOD_DENSE_FILE,
        QualityFindingCode.SOURCE_PARSE_ERRORS_PRESENT,
    }
)
