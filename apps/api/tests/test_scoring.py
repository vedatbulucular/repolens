"""Tests for deterministic repository health scoring."""

from collections import Counter
from dataclasses import replace
from typing import cast

import pytest

from repolens_api.code_structure.contracts import CodeStructureResult
from repolens_api.inventory.contracts import InventoryResult
from repolens_api.quality_findings.contracts import (
    QUALITY_WARNING_MESSAGES,
    QualityCategory,
    QualityCategoryCount,
    QualityEvidence,
    QualityEvidenceKind,
    QualityFinding,
    QualityFindingCode,
    QualityFindingsResult,
    QualitySeverity,
    QualitySummary,
    QualityWarning,
    QualityWarningCode,
)
from repolens_api.quality_findings.policy import (
    FINDING_TEXTS,
    POSITIVE_FINDING_CODES,
)
from repolens_api.scoring.contracts import (
    CategoryWeight,
    ConfidenceLevel,
    HealthBand,
    RepositoryHealthScore,
    ScoringLimits,
    ScoringWarningCode,
)
from repolens_api.scoring.errors import (
    InvalidScoringInput,
    InvalidScoringPolicy,
    ScoringLimitExceeded,
    ScoringTimeout,
)
from repolens_api.scoring.policy import (
    DEFAULT_SCORING_POLICY,
    IMPROVEMENT_FINDING_CODES,
)
from repolens_api.scoring.rules import health_band_for_score, round_half_up
from repolens_api.scoring.service import RepositoryScoringService


def _limits(**overrides: int) -> ScoringLimits:
    values = {
        "timeout_seconds": 5,
        "max_applied_rules": 200,
        "max_warnings": 100,
    }
    values.update(overrides)
    return ScoringLimits(**values)


def _finding(
    code: QualityFindingCode,
    *,
    paths: tuple[str, ...] = (),
    evidence: tuple[QualityEvidence, ...] = (),
) -> QualityFinding:
    text = FINDING_TEXTS[code]
    return QualityFinding(
        code=code,
        category=text.category,
        severity=text.severity,
        title=text.title,
        message=text.message,
        recommendation=text.recommendation,
        evidence=evidence,
        related_paths=paths,
    )


def _quality(
    findings: tuple[QualityFinding, ...],
    *,
    warnings: tuple[QualityWarning, ...] = (),
) -> QualityFindingsResult:
    severities = Counter(item.severity for item in findings)
    categories = Counter(item.category for item in findings)
    positive = sum(item.code in POSITIVE_FINDING_CODES for item in findings)
    return QualityFindingsResult(
        summary=QualitySummary(
            total_finding_count=len(findings),
            high_count=severities[QualitySeverity.HIGH],
            medium_count=severities[QualitySeverity.MEDIUM],
            low_count=severities[QualitySeverity.LOW],
            info_count=severities[QualitySeverity.INFO],
            category_counts=tuple(
                QualityCategoryCount(category=category, count=count)
                for category, count in sorted(
                    categories.items(),
                    key=lambda item: str(getattr(item[0], "value", item[0])),
                )
            ),
            positive_signal_count=positive,
            improvement_finding_count=len(findings) - positive,
        ),
        findings=findings,
        warnings=warnings,
    )


def _score(
    inventory: InventoryResult,
    structure: CodeStructureResult,
    quality: QualityFindingsResult,
    *,
    limits: ScoringLimits | None = None,
    service: RepositoryScoringService | None = None,
) -> RepositoryHealthScore:
    scorer = service or RepositoryScoringService(limits or _limits())
    return scorer.score(
        inventory=inventory,
        structure=structure,
        quality=quality,
    )


def test_no_improvements_keeps_every_category_at_one_hundred(
    inventory_result: InventoryResult,
    code_structure_result: CodeStructureResult,
) -> None:
    result = _score(
        inventory_result,
        code_structure_result,
        _quality((_finding(QualityFindingCode.DOCUMENTATION_PRESENT),)),
    )

    assert result.overall_score == 100
    assert result.health_band is HealthBand.EXCELLENT
    assert result.confidence is ConfidenceLevel.HIGH
    assert len(result.category_scores) == 6
    assert all(item.score == 100 for item in result.category_scores)
    assert result.total_positive_signal_count == 1
    assert result.total_penalty_points == 0


def test_positive_and_zero_penalty_info_findings_never_add_bonus_or_penalty(
    inventory_result: InventoryResult,
    code_structure_result: CodeStructureResult,
) -> None:
    result = _score(
        inventory_result,
        code_structure_result,
        _quality(
            (
                _finding(QualityFindingCode.TESTS_PRESENT),
                _finding(QualityFindingCode.MULTIPLE_TEST_FRAMEWORKS_PRESENT),
                _finding(QualityFindingCode.SECURITY_POLICY_MISSING),
            )
        ),
    )

    assert result.overall_score == 100
    assert all(not item.applied_rules for item in result.category_scores)
    assert result.total_positive_signal_count == 1


def test_single_code_specific_penalty_and_weighted_score(
    inventory_result: InventoryResult,
    code_structure_result: CodeStructureResult,
) -> None:
    result = _score(
        inventory_result,
        code_structure_result,
        _quality((_finding(QualityFindingCode.README_MISSING),)),
    )
    documentation = result.category_scores[0]

    assert documentation.category is QualityCategory.DOCUMENTATION
    assert documentation.score == 65
    assert documentation.weight == 20
    assert documentation.weighted_contribution == 13
    assert documentation.penalty_total == 35
    assert documentation.applied_rules[0].finding_code is QualityFindingCode.README_MISSING
    assert result.overall_score == 93


def test_multiple_categories_use_integer_half_up_weighting(
    inventory_result: InventoryResult,
    code_structure_result: CodeStructureResult,
) -> None:
    findings = tuple(
        _finding(code)
        for code in (
            QualityFindingCode.README_MISSING,
            QualityFindingCode.TESTS_MISSING,
            QualityFindingCode.LICENSE_MISSING,
            QualityFindingCode.CI_MISSING,
            QualityFindingCode.SOURCE_CONCENTRATION_HIGH,
            QualityFindingCode.ENTRY_POINT_MISSING,
        )
    )
    result = _score(
        inventory_result,
        code_structure_result,
        _quality(findings),
    )

    assert round_half_up(7_550, 100) == 76
    assert result.overall_score == 76
    assert result.health_band is HealthBand.GOOD


def test_repeated_file_findings_are_capped_and_duplicates_are_removed(
    inventory_result: InventoryResult,
    code_structure_result: CodeStructureResult,
) -> None:
    repeated = tuple(
        _finding(
            QualityFindingCode.OVERSIZED_SOURCE_FILE,
            paths=(f"src/module_{index}.py",),
            evidence=(
                QualityEvidence(
                    kind=QualityEvidenceKind.BYTE_COUNT,
                    value=140_000 + index,
                ),
            ),
        )
        for index in range(7)
    )
    result = _score(
        inventory_result,
        code_structure_result,
        _quality((*repeated, repeated[0])),
    )
    maintainability = next(
        item for item in result.category_scores if item.category is QualityCategory.MAINTAINABILITY
    )
    applied = maintainability.applied_rules[0]

    assert applied.occurrence_count == 7
    assert applied.scored_occurrence_count == 5
    assert applied.total_penalty == 20
    assert maintainability.score == 80
    assert {warning.code for warning in result.warnings} >= {
        ScoringWarningCode.SCORING_INPUT_DEDUPLICATED,
        ScoringWarningCode.SCORING_RULE_OCCURRENCES_CAPPED,
    }


def test_category_penalty_and_score_are_clamped(
    inventory_result: InventoryResult,
    code_structure_result: CodeStructureResult,
) -> None:
    repeated_codes = (
        QualityFindingCode.OVERSIZED_SOURCE_FILE,
        QualityFindingCode.SYMBOL_DENSE_FILE,
        QualityFindingCode.IMPORT_DENSE_FILE,
        QualityFindingCode.METHOD_DENSE_FILE,
    )
    findings = tuple(
        _finding(code, paths=(f"src/{code.value}_{index}.py",))
        for code in repeated_codes
        for index in range(5)
    ) + (
        _finding(QualityFindingCode.SOURCE_CONCENTRATION_HIGH),
        _finding(
            QualityFindingCode.SOURCE_PARSE_ERRORS_PRESENT,
            paths=tuple(f"src/broken_{index}.py" for index in range(10)),
        ),
        _finding(QualityFindingCode.STRUCTURE_WARNINGS_HIGH),
        _finding(QualityFindingCode.ROOT_FILE_DENSITY_HIGH),
    )
    result = _score(
        inventory_result,
        code_structure_result,
        _quality(findings),
    )
    maintainability = next(
        item for item in result.category_scores if item.category is QualityCategory.MAINTAINABILITY
    )

    assert maintainability.penalty_total == 100
    assert maintainability.score == 0
    assert 0 <= result.overall_score <= 100


@pytest.mark.parametrize(
    ("score", "expected"),
    [
        (100, HealthBand.EXCELLENT),
        (90, HealthBand.EXCELLENT),
        (89, HealthBand.GOOD),
        (75, HealthBand.GOOD),
        (74, HealthBand.FAIR),
        (60, HealthBand.FAIR),
        (59, HealthBand.NEEDS_ATTENTION),
        (40, HealthBand.NEEDS_ATTENTION),
        (39, HealthBand.POOR),
        (0, HealthBand.POOR),
    ],
)
def test_health_band_boundaries(score: int, expected: HealthBand) -> None:
    assert health_band_for_score(score, DEFAULT_SCORING_POLICY.health_bands).band is expected


def test_policy_maps_every_improvement_finding_exactly_once() -> None:
    mapped = [item.finding_code for item in DEFAULT_SCORING_POLICY.penalty_rules]

    assert set(mapped) == IMPROVEMENT_FINDING_CODES
    assert len(mapped) == len(set(mapped))
    assert sum(item.weight for item in DEFAULT_SCORING_POLICY.category_weights) == 100


def test_unknown_finding_is_not_scored_and_emits_safe_warning(
    inventory_result: InventoryResult,
    code_structure_result: CodeStructureResult,
) -> None:
    unknown = QualityFinding(
        code=cast(QualityFindingCode, "future_private_finding"),
        category=QualityCategory.DOCUMENTATION,
        severity=QualitySeverity.MEDIUM,
        title="PRIVATE TITLE",
        message="PRIVATE SOURCE TEXT",
        recommendation="PRIVATE COMMAND",
        evidence=(),
        related_paths=(),
    )
    result = _score(
        inventory_result,
        code_structure_result,
        _quality((unknown,)),
    )

    assert result.overall_score == 100
    assert result.warnings[0].code is ScoringWarningCode.UNKNOWN_SCORING_FINDING
    assert result.warnings[0].finding_code is None
    assert "PRIVATE" not in repr(result)


def test_input_order_does_not_change_result(
    inventory_result: InventoryResult,
    code_structure_result: CodeStructureResult,
) -> None:
    findings = (
        _finding(QualityFindingCode.CI_MISSING),
        _finding(QualityFindingCode.README_TOO_SMALL),
        _finding(QualityFindingCode.LOCKFILE_MISSING),
        _finding(QualityFindingCode.TESTS_PRESENT),
    )

    first = _score(
        inventory_result,
        code_structure_result,
        _quality(findings),
    )
    second = _score(
        inventory_result,
        code_structure_result,
        _quality(tuple(reversed(findings))),
    )

    assert first == second


def test_confidence_levels_do_not_change_score(
    inventory_result: InventoryResult,
    code_structure_result: CodeStructureResult,
) -> None:
    quality = _quality((_finding(QualityFindingCode.README_MISSING),))
    high = _score(inventory_result, code_structure_result, quality)
    medium_structure = replace(
        code_structure_result,
        summary=replace(
            code_structure_result.summary,
            supported_source_file_count=4,
            parsed_file_count=3,
            parse_error_file_count=1,
        ),
    )
    medium = _score(inventory_result, medium_structure, quality)
    low_structure = replace(
        code_structure_result,
        summary=replace(
            code_structure_result.summary,
            supported_source_file_count=0,
            parsed_file_count=0,
            parse_error_file_count=0,
        ),
    )
    low = _score(inventory_result, low_structure, quality)

    assert high.confidence is ConfidenceLevel.HIGH
    assert medium.confidence is ConfidenceLevel.MEDIUM
    assert low.confidence is ConfidenceLevel.LOW
    assert high.overall_score == medium.overall_score == low.overall_score == 93
    assert low.coverage.parsed_source_file_count == 0
    assert any(item.code is ScoringWarningCode.SCORING_CONFIDENCE_REDUCED for item in low.warnings)


def test_quality_truncation_forces_low_confidence(
    inventory_result: InventoryResult,
    code_structure_result: CodeStructureResult,
) -> None:
    warning = QualityWarning(
        code=QualityWarningCode.QUALITY_FINDINGS_TRUNCATED,
        relative_path=None,
        message=QUALITY_WARNING_MESSAGES[QualityWarningCode.QUALITY_FINDINGS_TRUNCATED],
    )
    result = _score(
        inventory_result,
        code_structure_result,
        _quality((), warnings=(warning,)),
    )

    assert result.confidence is ConfidenceLevel.LOW
    assert result.coverage.quality_warning_count == 1


def test_timeout_and_applied_rule_limit_are_fatal(
    inventory_result: InventoryResult,
    code_structure_result: CodeStructureResult,
) -> None:
    ticks = iter((0.0, 10.0))
    timeout_service = RepositoryScoringService(
        _limits(timeout_seconds=1),
        clock=lambda: next(ticks),
    )
    with pytest.raises(ScoringTimeout):
        _score(
            inventory_result,
            code_structure_result,
            _quality(()),
            service=timeout_service,
        )

    with pytest.raises(ScoringLimitExceeded):
        _score(
            inventory_result,
            code_structure_result,
            _quality(
                (
                    _finding(QualityFindingCode.README_MISSING),
                    _finding(QualityFindingCode.TESTS_MISSING),
                )
            ),
            limits=_limits(max_applied_rules=1),
        )


def test_warning_limit_is_deterministic(
    inventory_result: InventoryResult,
    code_structure_result: CodeStructureResult,
) -> None:
    unknowns = tuple(
        QualityFinding(
            code=cast(QualityFindingCode, f"future_{category.value}"),
            category=category,
            severity=QualitySeverity.LOW,
            title="private",
            message="private",
            recommendation="private",
            evidence=(),
            related_paths=(),
        )
        for category in QualityCategory
    )
    result = _score(
        inventory_result,
        code_structure_result,
        _quality(unknowns),
        limits=_limits(max_warnings=2),
    )

    assert len(result.warnings) == 2
    assert any(
        item.code is ScoringWarningCode.SCORING_WARNING_LIMIT_REACHED for item in result.warnings
    )
    assert result.coverage.scoring_warning_count == 2


def test_invalid_weights_and_limits_fail_safely(
    inventory_result: InventoryResult,
    code_structure_result: CodeStructureResult,
) -> None:
    invalid_policy = replace(
        DEFAULT_SCORING_POLICY,
        category_weights=(
            CategoryWeight(QualityCategory.DOCUMENTATION, 19),
            *DEFAULT_SCORING_POLICY.category_weights[1:],
        ),
    )
    with pytest.raises(InvalidScoringPolicy):
        _score(
            inventory_result,
            code_structure_result,
            _quality(()),
            service=RepositoryScoringService(
                _limits(),
                policy=invalid_policy,
            ),
        )

    with pytest.raises(ScoringLimitExceeded):
        _score(
            inventory_result,
            code_structure_result,
            _quality(()),
            limits=_limits(max_warnings=0),
        )


@pytest.mark.parametrize(
    "finding",
    [
        replace(
            _finding(QualityFindingCode.README_TOO_SMALL),
            evidence=(
                QualityEvidence(
                    QualityEvidenceKind.BYTE_COUNT,
                    -1,
                ),
            ),
        ),
        replace(
            _finding(QualityFindingCode.README_TOO_SMALL),
            category=cast(QualityCategory, "private_category"),
        ),
        replace(
            _finding(QualityFindingCode.README_TOO_SMALL),
            related_paths=("C:/private/README.md",),
        ),
    ],
)
def test_invalid_scoring_input_does_not_leak_values(
    inventory_result: InventoryResult,
    code_structure_result: CodeStructureResult,
    finding: QualityFinding,
) -> None:
    with pytest.raises(InvalidScoringInput) as raised:
        _score(
            inventory_result,
            code_structure_result,
            _quality((finding,)),
        )

    assert "private" not in str(raised.value).casefold()


def test_score_contains_no_source_document_command_token_or_policy_text(
    inventory_result: InventoryResult,
    code_structure_result: CodeStructureResult,
) -> None:
    result = _score(
        inventory_result,
        code_structure_result,
        _quality((_finding(QualityFindingCode.README_MISSING),)),
    )
    serialized = repr(result)

    for forbidden in (
        "PRIVATE_SOURCE_BODY",
        "PRIVATE README PARAGRAPH",
        "run-private-command",
        "processing-token-private",
        "/tmp/repolens-workspaces",
        r"C:\private",
        "DEFAULT_SCORING_POLICY",
    ):
        assert forbidden not in serialized
