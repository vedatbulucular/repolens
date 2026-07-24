"""Bounded orchestration for deterministic repository health scoring."""

import time
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass

from repolens_api.code_structure.contracts import CodeStructureResult
from repolens_api.inventory.contracts import InventoryResult
from repolens_api.inventory.policy import path_sort_key
from repolens_api.quality_findings.contracts import (
    QUALITY_WARNING_MESSAGES,
    QualityCategory,
    QualityEvidenceKind,
    QualityFinding,
    QualityFindingCode,
    QualityFindingsResult,
)
from repolens_api.quality_findings.policy import (
    FINDING_TEXTS,
    POSITIVE_FINDING_CODES,
    validate_quality_path,
)
from repolens_api.scoring.contracts import (
    SCORING_WARNING_MESSAGES,
    AppliedScoringRule,
    CategoryScore,
    ConfidenceLevel,
    RepositoryHealthScore,
    ScoreCoverage,
    ScoringLimits,
    ScoringPolicy,
    ScoringWarning,
    ScoringWarningCode,
)
from repolens_api.scoring.errors import (
    InvalidScoringInput,
    InvalidScoringPolicy,
    ScoringError,
    ScoringFailed,
    ScoringLimitExceeded,
    ScoringTimeout,
)
from repolens_api.scoring.policy import (
    CATEGORY_MAXIMUM_PENALTY,
    CATEGORY_STARTING_SCORE,
    DEFAULT_SCORING_POLICY,
    HEALTH_BAND_MESSAGES,
    HIGH_CONFIDENCE_MAX_PARSE_ERROR_PER_MILLE,
    HIGH_CONFIDENCE_MAX_WARNING_COUNT,
    IMPROVEMENT_FINDING_CODES,
    MEDIUM_CONFIDENCE_MAX_PARSE_ERROR_PER_MILLE,
    MEDIUM_CONFIDENCE_MAX_WARNING_COUNT,
    REPEATABLE_FINDING_CODES,
    WEIGHT_TOTAL,
)
from repolens_api.scoring.rules import (
    category_summary_code,
    clamp_score,
    health_band_for_score,
    round_half_up,
)


@dataclass(frozen=True, slots=True)
class _NormalizedFinding:
    code: QualityFindingCode | None
    category: QualityCategory
    related_paths: tuple[str, ...]
    evidence: tuple[tuple[QualityEvidenceKind, int], ...]


class RepositoryScoringService:
    """Score existing typed findings without filesystem or database access."""

    def __init__(
        self,
        limits: ScoringLimits,
        *,
        policy: ScoringPolicy = DEFAULT_SCORING_POLICY,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._limits = limits
        self._policy = policy
        self._clock = clock

    def score(
        self,
        *,
        inventory: InventoryResult,
        structure: CodeStructureResult,
        quality: QualityFindingsResult,
    ) -> RepositoryHealthScore:
        """Return one deterministic bounded health score."""
        try:
            self._validate_limits()
            self._validate_policy()
            deadline = self._clock() + self._limits.timeout_seconds
            self._check_deadline(deadline)
            self._validate_analysis_inputs(inventory, structure, quality)
            findings, deduplicated = self._normalize_findings(
                quality.findings,
                deadline,
            )
            warnings: list[ScoringWarning] = []
            if deduplicated:
                warnings.append(
                    self._warning(
                        ScoringWarningCode.SCORING_INPUT_DEDUPLICATED,
                    )
                )

            weights = {item.category: item.weight for item in self._policy.category_weights}
            rules = {item.finding_code: item for item in self._policy.penalty_rules}
            grouped: dict[QualityFindingCode, list[_NormalizedFinding]] = defaultdict(list)
            positive_counts: Counter[QualityCategory] = Counter()
            improvement_counts: Counter[QualityCategory] = Counter()
            for finding in findings:
                self._check_deadline(deadline)
                if finding.code is None:
                    improvement_counts[finding.category] += 1
                    warnings.append(
                        self._warning(
                            ScoringWarningCode.UNKNOWN_SCORING_FINDING,
                            category=finding.category,
                        )
                    )
                    continue
                if finding.code in POSITIVE_FINDING_CODES:
                    positive_counts[finding.category] += 1
                    continue
                improvement_counts[finding.category] += 1
                rule = rules.get(finding.code)
                if rule is None:
                    warnings.append(
                        self._warning(
                            ScoringWarningCode.UNKNOWN_SCORING_FINDING,
                            finding_code=finding.code,
                            category=finding.category,
                        )
                    )
                    continue
                grouped[finding.code].append(finding)

            applied_by_category: dict[QualityCategory, list[AppliedScoringRule]] = defaultdict(list)
            for code in sorted(grouped, key=lambda item: item.value):
                self._check_deadline(deadline)
                rule = rules[code]
                if rule.penalty_points == 0:
                    continue
                occurrence_count = sum(self._occurrence_count(item) for item in grouped[code])
                scored_count = min(occurrence_count, rule.maximum_occurrences)
                if occurrence_count > scored_count:
                    warnings.append(
                        self._warning(
                            ScoringWarningCode.SCORING_RULE_OCCURRENCES_CAPPED,
                            finding_code=code,
                            category=rule.category,
                        )
                    )
                if rule.explanation_code is None:
                    raise InvalidScoringPolicy
                applied_by_category[rule.category].append(
                    AppliedScoringRule(
                        finding_code=code,
                        category=rule.category,
                        occurrence_count=occurrence_count,
                        scored_occurrence_count=scored_count,
                        penalty_per_occurrence=rule.penalty_points,
                        total_penalty=scored_count * rule.penalty_points,
                        explanation_code=rule.explanation_code,
                    )
                )

            applied_count = sum(len(items) for items in applied_by_category.values())
            if applied_count > self._limits.max_applied_rules:
                raise ScoringLimitExceeded

            category_scores: list[CategoryScore] = []
            for category in QualityCategory:
                self._check_deadline(deadline)
                applied = tuple(
                    sorted(
                        applied_by_category[category],
                        key=lambda item: item.finding_code.value,
                    )
                )
                penalty_total = min(
                    CATEGORY_MAXIMUM_PENALTY,
                    sum(item.total_penalty for item in applied),
                )
                score = clamp_score(CATEGORY_STARTING_SCORE - penalty_total)
                weight = weights[category]
                category_scores.append(
                    CategoryScore(
                        category=category,
                        score=score,
                        weight=weight,
                        weighted_contribution=round_half_up(
                            score * weight,
                            WEIGHT_TOTAL,
                        ),
                        penalty_total=penalty_total,
                        improvement_finding_count=improvement_counts[category],
                        positive_signal_count=positive_counts[category],
                        applied_rules=applied,
                        summary_code=category_summary_code(penalty_total),
                    )
                )

            overall_score = clamp_score(
                round_half_up(
                    sum(item.score * item.weight for item in category_scores),
                    WEIGHT_TOTAL,
                )
            )
            band = health_band_for_score(overall_score, self._policy.health_bands)
            confidence = self._confidence(structure, quality, len(warnings))
            if confidence is not ConfidenceLevel.HIGH:
                warnings.append(
                    self._warning(
                        ScoringWarningCode.SCORING_CONFIDENCE_REDUCED,
                    )
                )
            bounded_warnings = self._bounded_warnings(warnings)
            coverage = ScoreCoverage(
                inventory_available=True,
                code_structure_available=True,
                quality_findings_available=True,
                parsed_source_file_count=structure.summary.parsed_file_count,
                parse_error_file_count=structure.summary.parse_error_file_count,
                quality_warning_count=len(quality.warnings),
                scoring_warning_count=len(bounded_warnings),
                evaluated_category_count=len(category_scores),
            )
            self._check_deadline(deadline)
            return RepositoryHealthScore(
                overall_score=overall_score,
                health_band=band.band,
                health_band_message=band.message,
                confidence=confidence,
                category_scores=tuple(category_scores),
                coverage=coverage,
                total_penalty_points=sum(item.penalty_total for item in category_scores),
                total_positive_signal_count=sum(positive_counts.values()),
                warnings=bounded_warnings,
            )
        except ScoringError:
            raise
        except (AttributeError, TypeError, ValueError):
            raise InvalidScoringInput from None
        except Exception:
            raise ScoringFailed from None

    def _validate_limits(self) -> None:
        if any(
            isinstance(value, bool) or not isinstance(value, int) or value <= 0
            for value in (
                self._limits.timeout_seconds,
                self._limits.max_applied_rules,
                self._limits.max_warnings,
            )
        ):
            raise ScoringLimitExceeded

    def _validate_policy(self) -> None:
        try:
            self._validate_policy_values()
        except InvalidScoringPolicy:
            raise
        except (AttributeError, KeyError, TypeError, ValueError):
            raise InvalidScoringPolicy from None

    def _validate_policy_values(self) -> None:
        weights = {item.category: item.weight for item in self._policy.category_weights}
        if (
            len(weights) != len(self._policy.category_weights)
            or set(weights) != set(QualityCategory)
            or any(
                isinstance(value, bool) or not isinstance(value, int) or value <= 0
                for value in weights.values()
            )
            or sum(weights.values()) != WEIGHT_TOTAL
        ):
            raise InvalidScoringPolicy

        rule_codes = [item.finding_code for item in self._policy.penalty_rules]
        if len(set(rule_codes)) != len(rule_codes) or set(rule_codes) != IMPROVEMENT_FINDING_CODES:
            raise InvalidScoringPolicy
        for rule in self._policy.penalty_rules:
            expected = FINDING_TEXTS[rule.finding_code]
            if (
                rule.category is not expected.category
                or isinstance(rule.penalty_points, bool)
                or not isinstance(rule.penalty_points, int)
                or not 0 <= rule.penalty_points <= CATEGORY_MAXIMUM_PENALTY
                or isinstance(rule.maximum_occurrences, bool)
                or not isinstance(rule.maximum_occurrences, int)
                or rule.maximum_occurrences <= 0
                or (rule.penalty_points == 0) is not (rule.explanation_code is None)
            ):
                raise InvalidScoringPolicy

        covered_scores = [
            score
            for score in range(101)
            if sum(
                band.minimum_score <= score <= band.maximum_score
                for band in self._policy.health_bands
            )
            == 1
        ]
        if (
            covered_scores != list(range(101))
            or len({item.band for item in self._policy.health_bands})
            != len(self._policy.health_bands)
            or any(
                isinstance(item.minimum_score, bool)
                or not isinstance(item.minimum_score, int)
                or isinstance(item.maximum_score, bool)
                or not isinstance(item.maximum_score, int)
                or HEALTH_BAND_MESSAGES.get(item.band) != item.message
                for item in self._policy.health_bands
            )
        ):
            raise InvalidScoringPolicy

    @staticmethod
    def _validate_analysis_inputs(
        inventory: InventoryResult,
        structure: CodeStructureResult,
        quality: QualityFindingsResult,
    ) -> None:
        summary = structure.summary
        values = (
            summary.supported_source_file_count,
            summary.parsed_file_count,
            summary.parse_error_file_count,
            len(quality.warnings),
        )
        if (
            inventory.schema_version != 1
            or any(
                isinstance(value, bool) or not isinstance(value, int) or value < 0
                for value in values
            )
            or summary.parsed_file_count > summary.supported_source_file_count
            or summary.parse_error_file_count > summary.supported_source_file_count
        ):
            raise InvalidScoringInput
        for warning in quality.warnings:
            if QUALITY_WARNING_MESSAGES.get(warning.code) != warning.message or (
                warning.relative_path is not None
                and validate_quality_path(warning.relative_path) != warning.relative_path
            ):
                raise InvalidScoringInput

    def _normalize_findings(
        self,
        findings: tuple[QualityFinding, ...],
        deadline: float,
    ) -> tuple[tuple[_NormalizedFinding, ...], bool]:
        normalized: dict[tuple[object, ...], _NormalizedFinding] = {}
        input_count = 0
        for finding in findings:
            input_count += 1
            self._check_deadline(deadline)
            try:
                category = QualityCategory(finding.category)
            except (TypeError, ValueError):
                raise InvalidScoringInput from None
            try:
                code: QualityFindingCode | None = QualityFindingCode(finding.code)
            except (TypeError, ValueError):
                code = None

            paths = tuple(
                sorted(
                    {validate_quality_path(path) for path in finding.related_paths},
                    key=path_sort_key,
                )
            )
            evidence_items: set[tuple[QualityEvidenceKind, int]] = set()
            for item in finding.evidence:
                if (
                    isinstance(item.value, bool)
                    or not isinstance(item.value, int)
                    or item.value < 0
                ):
                    raise InvalidScoringInput
                try:
                    kind = QualityEvidenceKind(item.kind)
                except (TypeError, ValueError):
                    raise InvalidScoringInput from None
                evidence_items.add((kind, item.value))
            evidence = tuple(sorted(evidence_items, key=lambda item: (item[0].value, item[1])))
            if code is not None:
                expected = FINDING_TEXTS[code]
                if (
                    category is not expected.category
                    or finding.title != expected.title
                    or finding.message != expected.message
                    or finding.recommendation != expected.recommendation
                ):
                    raise InvalidScoringInput
                key: tuple[object, ...] = (
                    code.value,
                    category.value,
                    paths,
                    tuple((kind.value, value) for kind, value in evidence),
                )
            else:
                key = ("unknown", category.value)
            normalized.setdefault(
                key,
                _NormalizedFinding(
                    code=code,
                    category=category,
                    related_paths=paths,
                    evidence=evidence,
                ),
            )
        ordered = tuple(
            sorted(
                normalized.values(),
                key=lambda item: (
                    item.category.value,
                    item.code.value if item.code is not None else "",
                    item.related_paths,
                    tuple((kind.value, value) for kind, value in item.evidence),
                ),
            )
        )
        return ordered, len(ordered) != input_count

    @staticmethod
    def _occurrence_count(finding: _NormalizedFinding) -> int:
        if finding.code in REPEATABLE_FINDING_CODES:
            return max(1, len(finding.related_paths))
        return 1

    @staticmethod
    def _confidence(
        structure: CodeStructureResult,
        quality: QualityFindingsResult,
        scoring_warning_count: int,
    ) -> ConfidenceLevel:
        summary = structure.summary
        supported = summary.supported_source_file_count
        parsed = summary.parsed_file_count
        parse_errors = summary.parse_error_file_count
        parse_error_ratio = parse_errors * 1_000 // max(supported, 1)
        warning_count = len(quality.warnings) + scoring_warning_count
        finding_truncated = any(
            warning.code.value == "quality_findings_truncated" for warning in quality.warnings
        )
        if (
            supported == 0
            or parsed == 0
            or parse_error_ratio > MEDIUM_CONFIDENCE_MAX_PARSE_ERROR_PER_MILLE
            or finding_truncated
        ):
            return ConfidenceLevel.LOW
        if (
            parse_error_ratio <= HIGH_CONFIDENCE_MAX_PARSE_ERROR_PER_MILLE
            and warning_count <= HIGH_CONFIDENCE_MAX_WARNING_COUNT
        ):
            return ConfidenceLevel.HIGH
        if warning_count <= MEDIUM_CONFIDENCE_MAX_WARNING_COUNT:
            return ConfidenceLevel.MEDIUM
        return ConfidenceLevel.LOW

    def _bounded_warnings(
        self,
        warnings: list[ScoringWarning],
    ) -> tuple[ScoringWarning, ...]:
        unique = {
            (
                warning.code.value,
                warning.finding_code.value if warning.finding_code else "",
                warning.category.value if warning.category else "",
            ): warning
            for warning in warnings
        }
        ordered = [unique[key] for key in sorted(unique)]
        if len(ordered) <= self._limits.max_warnings:
            return tuple(ordered)
        retained = ordered[: max(0, self._limits.max_warnings - 1)]
        retained.append(self._warning(ScoringWarningCode.SCORING_WARNING_LIMIT_REACHED))
        return tuple(
            sorted(
                retained,
                key=lambda item: (
                    item.code.value,
                    item.finding_code.value if item.finding_code else "",
                    item.category.value if item.category else "",
                ),
            )
        )

    @staticmethod
    def _warning(
        code: ScoringWarningCode,
        *,
        finding_code: QualityFindingCode | None = None,
        category: QualityCategory | None = None,
    ) -> ScoringWarning:
        return ScoringWarning(
            code=code,
            finding_code=finding_code,
            category=category,
            message=SCORING_WARNING_MESSAGES[code],
        )

    def _check_deadline(self, deadline: float) -> None:
        if self._clock() >= deadline:
            raise ScoringTimeout
