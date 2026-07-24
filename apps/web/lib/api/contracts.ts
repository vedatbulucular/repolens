export type AnalysisStatus = "queued" | "processing" | "completed" | "failed";

export type Repository = {
  id: string;
  canonical_url: string;
  owner: string;
  name: string;
  default_branch: string | null;
};

export type Analysis = {
  id: string;
  status: AnalysisStatus;
  requested_at: string;
  started_at: string | null;
  completed_at: string | null;
  error_message: string | null;
  error_code: string | null;
  repository: Repository;
};

export type SafeWarning = {
  code: string;
  relative_path?: string | null;
  message: string;
  finding_code?: string | null;
  category?: string | null;
};

export type QualityFinding = {
  code: string;
  category: string;
  severity: string;
  title: string;
  message: string;
  recommendation: string;
  evidence: Array<{ kind: string; value: number }>;
  related_paths: string[];
};

export type CategoryScore = {
  category: string;
  score: number;
  weight: number;
  penalty_total: number;
  improvement_finding_count: number;
  positive_signal_count: number;
};

export type AnalysisResult = {
  analysis_id: string;
  result_schema_version: number;
  repository: Repository;
  repository_summary: {
    regular_file_count: number;
    analyzed_directory_count: number;
    total_file_bytes: number;
  };
  languages: Array<{
    name: string;
    file_count: number;
    total_bytes: number;
    percentage: number;
  }>;
  important_files: Array<{
    kind: string;
    count: number;
    paths: string[];
    truncated: boolean;
  }>;
  technologies: Array<{
    name: string;
    category: string;
    confidence: string;
    evidence: Array<{ evidence_type: string; relative_path: string }>;
  }>;
  entry_points: Array<{
    kind: string;
    relative_path: string;
    confidence: string;
    evidence_type: string;
  }>;
  warnings: SafeWarning[];
  code_structure: {
    summary: {
      supported_source_file_count: number;
      parsed_file_count: number;
      parse_error_file_count: number;
      total_symbol_count: number;
      total_function_count: number;
      total_class_count: number;
      total_method_count: number;
      total_import_count: number;
    };
    files: Array<{
      relative_path: string;
      language: string;
      symbol_count: number;
      import_count: number;
      class_count: number;
      function_count: number;
      method_count: number;
      parse_status: string;
    }>;
    symbols: Array<{
      relative_path: string;
      kind: string;
      name: string;
      qualified_name: string;
    }>;
    imports: Array<{
      relative_path: string;
      module: string;
      imported_names: string[];
    }>;
    warnings: SafeWarning[];
  } | null;
  quality_findings: {
    summary: {
      positive_signal_count: number;
      improvement_finding_count: number;
    };
    findings: QualityFinding[];
    warnings: SafeWarning[];
  } | null;
  health_score: {
    overall_score: number;
    health_band: string;
    health_band_message: string;
    confidence: string;
    category_scores: CategoryScore[];
    warnings: SafeWarning[];
  } | null;
};

const object = (value: unknown): Record<string, unknown> => {
  if (typeof value !== "object" || value === null || Array.isArray(value)) {
    throw new Error("invalid response");
  }
  return value as Record<string, unknown>;
};

const text = (value: unknown): string => {
  if (typeof value !== "string") throw new Error("invalid response");
  return value;
};

const nullableText = (value: unknown): string | null => {
  if (value === null) return null;
  return text(value);
};

const number = (value: unknown): number => {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw new Error("invalid response");
  }
  return value;
};

const boolean = (value: unknown): boolean => {
  if (typeof value !== "boolean") throw new Error("invalid response");
  return value;
};

const list = <T>(value: unknown, parser: (item: unknown) => T): T[] => {
  if (!Array.isArray(value)) throw new Error("invalid response");
  return value.map(parser);
};

const repository = (value: unknown): Repository => {
  const item = object(value);
  const canonicalUrl = text(item.canonical_url);
  const parsed = new URL(canonicalUrl);
  const segments = parsed.pathname.split("/").filter(Boolean);
  if (
    parsed.protocol !== "https:" ||
    parsed.hostname !== "github.com" ||
    parsed.port ||
    parsed.username ||
    parsed.password ||
    parsed.search ||
    parsed.hash ||
    segments.length !== 2
  ) {
    throw new Error("invalid response");
  }
  return {
    id: text(item.id),
    canonical_url: canonicalUrl,
    owner: text(item.owner),
    name: text(item.name),
    default_branch: nullableText(item.default_branch),
  };
};

export const parseAnalysis = (value: unknown): Analysis => {
  const item = object(value);
  const status = text(item.status);
  if (!["queued", "processing", "completed", "failed"].includes(status)) {
    throw new Error("invalid response");
  }
  return {
    id: text(item.id),
    status: status as AnalysisStatus,
    requested_at: text(item.requested_at),
    started_at: nullableText(item.started_at),
    completed_at: nullableText(item.completed_at),
    error_message: nullableText(item.error_message),
    error_code: nullableText(item.error_code),
    repository: repository(item.repository),
  };
};

const warning = (value: unknown): SafeWarning => {
  const item = object(value);
  return {
    code: text(item.code),
    message: text(item.message),
    ...(item.relative_path !== undefined
      ? { relative_path: nullableText(item.relative_path) }
      : {}),
    ...(item.finding_code !== undefined
      ? { finding_code: nullableText(item.finding_code) }
      : {}),
    ...(item.category !== undefined ? { category: nullableText(item.category) } : {}),
  };
};

const finding = (value: unknown): QualityFinding => {
  const item = object(value);
  return {
    code: text(item.code),
    category: text(item.category),
    severity: text(item.severity),
    title: text(item.title),
    message: text(item.message),
    recommendation: text(item.recommendation),
    evidence: list(item.evidence, (raw) => {
      const evidence = object(raw);
      return { kind: text(evidence.kind), value: number(evidence.value) };
    }),
    related_paths: list(item.related_paths, text),
  };
};

const parseStructure = (value: unknown): AnalysisResult["code_structure"] => {
  if (value === null) return null;
  const item = object(value);
  const summary = object(item.summary);
  return {
    summary: {
      supported_source_file_count: number(summary.supported_source_file_count),
      parsed_file_count: number(summary.parsed_file_count),
      parse_error_file_count: number(summary.parse_error_file_count),
      total_symbol_count: number(summary.total_symbol_count),
      total_function_count: number(summary.total_function_count),
      total_class_count: number(summary.total_class_count),
      total_method_count: number(summary.total_method_count),
      total_import_count: number(summary.total_import_count),
    },
    files: list(item.files, (raw) => {
      const file = object(raw);
      return {
        relative_path: text(file.relative_path),
        language: text(file.language),
        symbol_count: number(file.symbol_count),
        import_count: number(file.import_count),
        class_count: number(file.class_count),
        function_count: number(file.function_count),
        method_count: number(file.method_count),
        parse_status: text(file.parse_status),
      };
    }),
    symbols: list(item.symbols, (raw) => {
      const symbol = object(raw);
      return {
        relative_path: text(symbol.relative_path),
        kind: text(symbol.kind),
        name: text(symbol.name),
        qualified_name: text(symbol.qualified_name),
      };
    }),
    imports: list(item.imports, (raw) => {
      const entry = object(raw);
      return {
        relative_path: text(entry.relative_path),
        module: text(entry.module),
        imported_names: list(entry.imported_names, text),
      };
    }),
    warnings: list(item.warnings, warning),
  };
};

const parseQuality = (value: unknown): AnalysisResult["quality_findings"] => {
  if (value === null) return null;
  const item = object(value);
  const summary = object(item.summary);
  return {
    summary: {
      positive_signal_count: number(summary.positive_signal_count),
      improvement_finding_count: number(summary.improvement_finding_count),
    },
    findings: list(item.findings, finding),
    warnings: list(item.warnings, warning),
  };
};

const parseHealth = (value: unknown): AnalysisResult["health_score"] => {
  if (value === null) return null;
  const item = object(value);
  return {
    overall_score: number(item.overall_score),
    health_band: text(item.health_band),
    health_band_message: text(item.health_band_message),
    confidence: text(item.confidence),
    category_scores: list(item.category_scores, (raw) => {
      const category = object(raw);
      return {
        category: text(category.category),
        score: number(category.score),
        weight: number(category.weight),
        penalty_total: number(category.penalty_total),
        improvement_finding_count: number(category.improvement_finding_count),
        positive_signal_count: number(category.positive_signal_count),
      };
    }),
    warnings: list(item.warnings, warning),
  };
};

export const parseResult = (value: unknown): AnalysisResult => {
  const item = object(value);
  const summary = object(item.repository_summary);
  return {
    analysis_id: text(item.analysis_id),
    result_schema_version: number(item.result_schema_version),
    repository: repository(item.repository),
    repository_summary: {
      regular_file_count: number(summary.regular_file_count),
      analyzed_directory_count: number(summary.analyzed_directory_count),
      total_file_bytes: number(summary.total_file_bytes),
    },
    languages: list(item.languages, (raw) => {
      const language = object(raw);
      return {
        name: text(language.name),
        file_count: number(language.file_count),
        total_bytes: number(language.total_bytes),
        percentage: number(language.percentage),
      };
    }),
    important_files: list(item.important_files, (raw) => {
      const group = object(raw);
      return {
        kind: text(group.kind),
        count: number(group.count),
        paths: list(group.paths, text),
        truncated: boolean(group.truncated),
      };
    }),
    technologies: list(item.technologies, (raw) => {
      const technology = object(raw);
      return {
        name: text(technology.name),
        category: text(technology.category),
        confidence: text(technology.confidence),
        evidence: list(technology.evidence, (evidenceRaw) => {
          const evidence = object(evidenceRaw);
          return {
            evidence_type: text(evidence.evidence_type),
            relative_path: text(evidence.relative_path),
          };
        }),
      };
    }),
    entry_points: list(item.entry_points, (raw) => {
      const entry = object(raw);
      return {
        kind: text(entry.kind),
        relative_path: text(entry.relative_path),
        confidence: text(entry.confidence),
        evidence_type: text(entry.evidence_type),
      };
    }),
    warnings: list(item.warnings, warning),
    code_structure: parseStructure(item.code_structure),
    quality_findings: parseQuality(item.quality_findings),
    health_score: parseHealth(item.health_score),
  };
};
