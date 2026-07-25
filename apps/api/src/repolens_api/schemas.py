"""HTTP request and response models exposed by the API."""

from collections import Counter
from pathlib import PurePosixPath, PureWindowsPath
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from repolens_api.code_structure.contracts import (
    SOURCE_STRUCTURE_WARNING_MESSAGES,
    SourceStructureWarningCode,
)
from repolens_api.quality_findings.contracts import (
    QUALITY_WARNING_MESSAGES,
    QualityCategory,
    QualityEvidenceKind,
    QualityFindingCode,
    QualitySeverity,
    QualityWarningCode,
)
from repolens_api.quality_findings.policy import FINDING_TEXTS, POSITIVE_FINDING_CODES
from repolens_api.scoring.contracts import (
    SCORING_WARNING_MESSAGES,
    CategorySummaryCode,
    ConfidenceLevel,
    HealthBand,
    ScoringExplanationCode,
    ScoringWarningCode,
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


def _relative_path(value: str) -> str:
    posix_path = PurePosixPath(value)
    if (
        not value
        or posix_path.is_absolute()
        or PureWindowsPath(value).is_absolute()
        or "\\" in value
        or any(part in {"", ".", ".."} for part in posix_path.parts)
    ):
        raise ValueError("invalid relative path")
    return value


RelativePath = Annotated[str, AfterValidator(_relative_path)]
NonNegativeInt = Annotated[int, Field(ge=0)]


class HealthResponse(BaseModel):
    """Successful health-check response."""

    status: Literal["ok"]
    service: str
    version: str


class ReadinessChecksResponse(BaseModel):
    """Safe dependency readiness states."""

    database: Literal["ok", "unavailable"]
    redis: Literal["ok", "unavailable"]


class ReadinessResponse(BaseModel):
    """Readiness response without connection or exception details."""

    status: Literal["ready", "not_ready"]
    service: str
    version: str
    checks: ReadinessChecksResponse


class AnalysisCreateRequest(BaseModel):
    """Request body for a new analysis job."""

    repository_url: str


class RepositoryResponse(BaseModel):
    """Canonical repository identity returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    canonical_url: str
    owner: str
    name: str
    default_branch: str | None


class AnalysisResponse(BaseModel):
    """Current state of an analysis job."""

    id: UUID
    status: Literal["queued", "processing", "completed", "failed"]
    requested_at: AwareDatetime
    started_at: AwareDatetime | None
    completed_at: AwareDatetime | None
    error_message: str | None
    error_code: str | None
    repository: RepositoryResponse


class InventoryPayloadModel(BaseModel):
    """Strict base for persisted inventory payload components."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class DirectoryFileCountResponse(InventoryPayloadModel):
    """Recursive file count for one repository directory."""

    relative_path: RelativePath
    file_count: int


class RepositorySummaryResponse(InventoryPayloadModel):
    """Typed aggregate inventory metadata."""

    regular_file_count: int
    analyzed_directory_count: int
    total_file_bytes: int
    max_directory_depth: int
    top_level_directories: list[RelativePath]
    directories_by_file_count: list[DirectoryFileCountResponse]
    ignored_directory_count: int
    binary_file_count: int
    unreadable_file_count: int
    skipped_content_file_count: int
    sensitive_file_count: int


class LanguageStatisticResponse(InventoryPayloadModel):
    """Typed byte-weighted language statistic."""

    name: str
    file_count: int
    total_bytes: int
    percentage: float


class ImportantFileGroupResponse(InventoryPayloadModel):
    """Typed important-file evidence group."""

    kind: str
    count: int
    paths: list[RelativePath]
    truncated: bool


class TechnologyEvidenceResponse(InventoryPayloadModel):
    """Typed evidence for one technology finding."""

    evidence_type: str
    relative_path: RelativePath


class TechnologyFindingResponse(InventoryPayloadModel):
    """Typed deduplicated technology finding."""

    name: str
    category: str
    confidence: Literal["high", "medium"]
    evidence: list[TechnologyEvidenceResponse]
    evidence_truncated: bool


class EntryPointFindingResponse(InventoryPayloadModel):
    """Typed conservative entry-point finding."""

    kind: str
    relative_path: RelativePath
    confidence: Literal["high", "medium"]
    evidence_type: str


class InventoryWarningResponse(InventoryPayloadModel):
    """Typed safe inventory warning."""

    code: str
    relative_path: RelativePath | None
    message: str


class InventoryPayloadResponse(InventoryPayloadModel):
    """Strict schema for persisted version 1 inventory payloads."""

    repository_summary: RepositorySummaryResponse
    languages: list[LanguageStatisticResponse]
    important_files: list[ImportantFileGroupResponse]
    technologies: list[TechnologyFindingResponse]
    entry_points: list[EntryPointFindingResponse]
    warnings: list[InventoryWarningResponse]


class SourceLanguageFileCountResponse(InventoryPayloadModel):
    """Supported source-file count for one language."""

    language: str
    file_count: int


class CodeStructureSummaryResponse(InventoryPayloadModel):
    """Typed repository-wide source-structure counters."""

    supported_source_file_count: int
    parsed_file_count: int
    skipped_file_count: int
    parse_error_file_count: int
    total_symbol_count: int
    total_function_count: int
    total_class_count: int
    total_method_count: int
    total_import_count: int
    language_file_counts: list[SourceLanguageFileCountResponse]


class SourceFileStructureResponse(InventoryPayloadModel):
    """Typed structural counters for one supported source file."""

    relative_path: RelativePath
    language: Literal["Python", "TypeScript", "JavaScript"]
    category: str
    line_count: int
    symbol_count: int
    import_count: int
    class_count: int
    function_count: int
    method_count: int
    parse_status: Literal["parsed", "partial", "failed", "skipped"]
    has_syntax_errors: bool


class SourceSymbolResponse(InventoryPayloadModel):
    """Typed source declaration without its body or literal values."""

    relative_path: RelativePath
    language: Literal["Python", "TypeScript", "JavaScript"]
    kind: Literal["function", "async_function", "class", "method", "async_method"]
    name: str
    qualified_name: str
    start_line: int
    end_line: int
    parent_name: str | None
    parameter_count: int
    is_exported: bool
    is_public: bool


class SourceImportResponse(InventoryPayloadModel):
    """Typed normalized import without its complete source statement."""

    relative_path: RelativePath
    language: Literal["Python", "TypeScript", "JavaScript"]
    module: str
    imported_names: list[str]
    import_kind: Literal[
        "python_import",
        "python_from_import",
        "ecmascript_import",
        "commonjs_require",
    ]
    is_relative: bool
    start_line: int


class SourceStructureWarningResponse(InventoryPayloadModel):
    """Typed safe source-analysis warning."""

    code: Literal[
        "source_parse_failed",
        "source_syntax_error",
        "unsupported_source_encoding",
        "source_file_too_large",
        "source_file_unreadable",
        "source_symbols_truncated",
        "source_imports_truncated",
        "structure_warning_limit_reached",
    ]
    relative_path: RelativePath | None
    message: str

    @model_validator(mode="after")
    def validate_fixed_message(self) -> "SourceStructureWarningResponse":
        """Reject stored parser diagnostics or other non-contract warning text."""
        code = SourceStructureWarningCode(self.code)
        if self.message != SOURCE_STRUCTURE_WARNING_MESSAGES[code]:
            raise ValueError("invalid source-structure warning message")
        return self


class CodeStructureResponse(InventoryPayloadModel):
    """Strict persisted source-structure payload."""

    summary: CodeStructureSummaryResponse
    files: list[SourceFileStructureResponse]
    symbols: list[SourceSymbolResponse]
    imports: list[SourceImportResponse]
    warnings: list[SourceStructureWarningResponse]


class InventoryPayloadV2Response(InventoryPayloadResponse):
    """Strict schema for version 2 inventory and source structure."""

    code_structure: CodeStructureResponse


class QualityEvidenceResponse(InventoryPayloadModel):
    """Typed bounded numeric evidence for one quality finding."""

    kind: QualityEvidenceKind
    value: NonNegativeInt


class QualityFindingResponse(InventoryPayloadModel):
    """Typed deterministic finding with fixed public text."""

    code: QualityFindingCode
    category: QualityCategory
    severity: QualitySeverity
    title: str
    message: str
    recommendation: str
    evidence: list[QualityEvidenceResponse]
    related_paths: list[RelativePath]

    @model_validator(mode="after")
    def validate_fixed_metadata(self) -> "QualityFindingResponse":
        """Reject stored text or classifications outside the fixed rule contract."""
        expected = FINDING_TEXTS[self.code]
        if (
            self.category is not expected.category
            or self.severity is not expected.severity
            or self.title != expected.title
            or self.message != expected.message
            or self.recommendation != expected.recommendation
        ):
            raise ValueError("invalid quality finding metadata")
        return self


class QualityCategoryCountResponse(InventoryPayloadModel):
    """Finding count for one quality category."""

    category: QualityCategory
    count: NonNegativeInt


class QualitySummaryResponse(InventoryPayloadModel):
    """Typed quality-finding counters without a score."""

    total_finding_count: NonNegativeInt
    high_count: NonNegativeInt
    medium_count: NonNegativeInt
    low_count: NonNegativeInt
    info_count: NonNegativeInt
    category_counts: list[QualityCategoryCountResponse]
    positive_signal_count: NonNegativeInt
    improvement_finding_count: NonNegativeInt


class QualityWarningResponse(InventoryPayloadModel):
    """Typed safe quality-analysis warning."""

    code: QualityWarningCode
    relative_path: RelativePath | None
    message: str

    @model_validator(mode="after")
    def validate_fixed_message(self) -> "QualityWarningResponse":
        """Reject document contents and exception text in stored warnings."""
        if self.message != QUALITY_WARNING_MESSAGES[self.code]:
            raise ValueError("invalid quality warning message")
        return self


class QualityFindingsResponse(InventoryPayloadModel):
    """Strict persisted repository-quality payload."""

    summary: QualitySummaryResponse
    findings: list[QualityFindingResponse]
    warnings: list[QualityWarningResponse]

    @model_validator(mode="after")
    def validate_summary_and_uniqueness(self) -> "QualityFindingsResponse":
        """Reject inconsistent counters and duplicate persisted findings."""
        severity_counts = Counter(item.severity for item in self.findings)
        category_counts = Counter(item.category for item in self.findings)
        stored_categories = {item.category: item.count for item in self.summary.category_counts}
        positive_count = sum(item.code in POSITIVE_FINDING_CODES for item in self.findings)
        keys = {
            (
                item.code,
                tuple((evidence.kind, evidence.value) for evidence in item.evidence),
                tuple(item.related_paths),
            )
            for item in self.findings
        }
        if (
            len(stored_categories) != len(self.summary.category_counts)
            or stored_categories != category_counts
            or len(keys) != len(self.findings)
            or self.summary.total_finding_count != len(self.findings)
            or self.summary.high_count != severity_counts[QualitySeverity.HIGH]
            or self.summary.medium_count != severity_counts[QualitySeverity.MEDIUM]
            or self.summary.low_count != severity_counts[QualitySeverity.LOW]
            or self.summary.info_count != severity_counts[QualitySeverity.INFO]
            or self.summary.positive_signal_count != positive_count
            or self.summary.improvement_finding_count != len(self.findings) - positive_count
        ):
            raise ValueError("invalid quality findings summary")
        return self


class InventoryPayloadV3Response(InventoryPayloadV2Response):
    """Strict schema for version 3 quality findings."""

    quality_findings: QualityFindingsResponse


class AppliedScoringRuleResponse(InventoryPayloadModel):
    """Typed explanation of one applied finding penalty."""

    finding_code: QualityFindingCode
    category: QualityCategory
    occurrence_count: Annotated[int, Field(gt=0)]
    scored_occurrence_count: Annotated[int, Field(gt=0)]
    penalty_per_occurrence: Annotated[int, Field(gt=0, le=100)]
    total_penalty: Annotated[int, Field(gt=0)]
    explanation_code: ScoringExplanationCode


class CategoryScoreResponse(InventoryPayloadModel):
    """Typed explainable score for one quality category."""

    category: QualityCategory
    score: Annotated[int, Field(ge=0, le=100)]
    weight: Annotated[int, Field(gt=0, le=100)]
    weighted_contribution: Annotated[int, Field(ge=0, le=100)]
    penalty_total: Annotated[int, Field(ge=0, le=100)]
    improvement_finding_count: NonNegativeInt
    positive_signal_count: NonNegativeInt
    applied_rules: list[AppliedScoringRuleResponse]
    summary_code: CategorySummaryCode

    @model_validator(mode="after")
    def validate_category_calculation(self) -> "CategoryScoreResponse":
        """Reject an inconsistent category score or applied rule."""
        policy_rules = {item.finding_code: item for item in DEFAULT_SCORING_POLICY.penalty_rules}
        for applied in self.applied_rules:
            policy = policy_rules.get(applied.finding_code)
            if (
                policy is None
                or applied.category is not self.category
                or policy.category is not self.category
                or policy.explanation_code is not applied.explanation_code
                or policy.penalty_points != applied.penalty_per_occurrence
                or applied.scored_occurrence_count > applied.occurrence_count
                or applied.scored_occurrence_count > policy.maximum_occurrences
                or applied.total_penalty
                != applied.scored_occurrence_count * applied.penalty_per_occurrence
            ):
                raise ValueError("invalid applied scoring rule")
        expected_penalty = min(
            100,
            sum(item.total_penalty for item in self.applied_rules),
        )
        if (
            self.penalty_total != expected_penalty
            or self.score != 100 - expected_penalty
            or self.weighted_contribution != round_half_up(self.score * self.weight, WEIGHT_TOTAL)
            or self.summary_code is not category_summary_code(expected_penalty)
            or len({item.finding_code for item in self.applied_rules}) != len(self.applied_rules)
        ):
            raise ValueError("invalid category score")
        return self


class ScoreCoverageResponse(InventoryPayloadModel):
    """Typed summary of scoring data coverage."""

    inventory_available: bool
    code_structure_available: bool
    quality_findings_available: bool
    parsed_source_file_count: NonNegativeInt
    parse_error_file_count: NonNegativeInt
    quality_warning_count: NonNegativeInt
    scoring_warning_count: NonNegativeInt
    evaluated_category_count: NonNegativeInt


class ScoringWarningResponse(InventoryPayloadModel):
    """Typed safe scoring warning."""

    code: ScoringWarningCode
    finding_code: QualityFindingCode | None
    category: QualityCategory | None
    message: str

    @model_validator(mode="after")
    def validate_fixed_message(self) -> "ScoringWarningResponse":
        """Reject warning text outside the fixed scoring contract."""
        if self.message != SCORING_WARNING_MESSAGES[self.code]:
            raise ValueError("invalid scoring warning message")
        return self


class RepositoryHealthScoreResponse(InventoryPayloadModel):
    """Strict deterministic repository health-score payload."""

    overall_score: Annotated[int, Field(ge=0, le=100)]
    health_band: HealthBand
    health_band_message: str
    confidence: ConfidenceLevel
    category_scores: list[CategoryScoreResponse]
    coverage: ScoreCoverageResponse
    total_penalty_points: NonNegativeInt
    total_positive_signal_count: NonNegativeInt
    warnings: list[ScoringWarningResponse]

    @model_validator(mode="after")
    def validate_health_score(self) -> "RepositoryHealthScoreResponse":
        """Reject inconsistent weights, bands, totals, or coverage."""
        scores = {item.category: item for item in self.category_scores}
        weights = {item.category: item.weight for item in DEFAULT_SCORING_POLICY.category_weights}
        expected_overall = round_half_up(
            sum(item.score * item.weight for item in self.category_scores),
            WEIGHT_TOTAL,
        )
        expected_band = health_band_for_score(
            expected_overall,
            DEFAULT_SCORING_POLICY.health_bands,
        )
        warning_keys = {(item.code, item.finding_code, item.category) for item in self.warnings}
        if (
            len(scores) != len(self.category_scores)
            or set(scores) != set(QualityCategory)
            or any(item.weight != weights[item.category] for item in self.category_scores)
            or self.overall_score != expected_overall
            or self.health_band is not expected_band.band
            or self.health_band_message != HEALTH_BAND_MESSAGES[self.health_band]
            or self.total_penalty_points != sum(item.penalty_total for item in self.category_scores)
            or self.total_positive_signal_count
            != sum(item.positive_signal_count for item in self.category_scores)
            or not self.coverage.inventory_available
            or not self.coverage.code_structure_available
            or not self.coverage.quality_findings_available
            or self.coverage.evaluated_category_count != len(QualityCategory)
            or self.coverage.scoring_warning_count != len(self.warnings)
            or len(warning_keys) != len(self.warnings)
        ):
            raise ValueError("invalid repository health score")
        return self


class InventoryPayloadV4Response(InventoryPayloadV3Response):
    """Strict schema for version 4 repository health scoring."""

    health_score: RepositoryHealthScoreResponse

    @model_validator(mode="after")
    def validate_scoring_input_alignment(self) -> "InventoryPayloadV4Response":
        """Reject a health score that does not match its typed source results."""
        coverage = self.health_score.coverage
        applied_codes = {
            applied.finding_code
            for category in self.health_score.category_scores
            for applied in category.applied_rules
        }
        quality_codes = {finding.code for finding in self.quality_findings.findings}
        if (
            coverage.parsed_source_file_count != self.code_structure.summary.parsed_file_count
            or coverage.parse_error_file_count != self.code_structure.summary.parse_error_file_count
            or coverage.quality_warning_count != len(self.quality_findings.warnings)
            or not applied_codes <= quality_codes
            or self.health_score.total_positive_signal_count
            > self.quality_findings.summary.positive_signal_count
            or sum(item.improvement_finding_count for item in self.health_score.category_scores)
            > self.quality_findings.summary.improvement_finding_count
        ):
            raise ValueError("health score does not match its analysis inputs")
        return self


class AnalysisResultResponse(InventoryPayloadResponse):
    """Completed analysis result with lifecycle and repository metadata."""

    analysis_id: UUID
    result_schema_version: int
    repository: RepositoryResponse
    code_structure: CodeStructureResponse | None = None
    quality_findings: QualityFindingsResponse | None = None
    health_score: RepositoryHealthScoreResponse | None = None
    requested_at: AwareDatetime
    started_at: AwareDatetime | None
    completed_at: AwareDatetime | None


class ProblemDetail(BaseModel):
    """Machine-readable API error response."""

    type: str
    title: str
    status: int
    detail: str
    error_code: str | None = None
