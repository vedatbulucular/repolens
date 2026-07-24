# ADR 0008: Deterministic repository health scoring

- **Status:** Accepted
- **Date:** 2026-07-24

## Context

Stage 5 produces immutable, typed quality findings with fixed codes, metadata, bounded numeric evidence, and safe repository-relative paths. RepoLens needs category and overall readiness scores that are reproducible, reviewable, safe to persist, and honest about incomplete analysis coverage. A severity-only calculation would hide important product decisions, while free-generated explanations would be difficult to test and could expose untrusted text.

## Decision

Stage 6 adds a filesystem-free scoring service that consumes only `InventoryResult`, `CodeStructureResult`, and `QualityFindingsResult`. It never reads repository content, executes commands, opens a database transaction, or copies finding prose into the score.

Each of the six categories starts at 100. Only improvement findings can reduce a score. Positive signals are counted as supporting evidence but never award bonus points or raise a category above 100. Every known improvement finding code has an explicit typed rule containing its category, penalty, maximum scored occurrences, and fixed explanation code. Duplicate inputs use a deterministic key made from the finding code, category, normalized related paths, and normalized bounded evidence.

The category weights are:

| Category | Weight |
| --- | ---: |
| documentation | 20 |
| testing | 20 |
| maintainability | 20 |
| automation | 15 |
| onboarding | 15 |
| project_governance | 10 |

The weights must be positive integers totaling exactly 100. A category score is `max(0, 100 - min(100, category penalties))`. File-level rules have occurrence caps: oversized, symbol-dense, import-dense, and method-dense source findings affect at most five occurrences, while parse-error findings affect at most ten. Repository-level rules affect at most one occurrence.

The overall score is the weighted sum of category scores divided by 100. Division uses integer half-up arithmetic rather than language-default or banker's rounding. Weighted contribution fields use the same rule.

The fixed inclusive health bands are:

| Band | Score |
| --- | ---: |
| excellent | 90–100 |
| good | 75–89 |
| fair | 60–74 |
| needs_attention | 40–59 |
| poor | 0–39 |

Band messages, category summaries, applied-rule explanations, and warnings come from fixed allowlists. Unknown finding codes do not fail the analysis, affect scores, or expose their raw value; they produce a safe bounded warning. Invalid typed inputs, invalid policy, timeouts, or configured limit violations are fatal safe scoring errors.

`ScoreCoverage` reports availability of the three inputs, parsed and parse-error counts, quality and scoring warning counts, and the number of evaluated categories. `ConfidenceLevel` is derived deterministically as `high`, `medium`, or `low` from supported/parsed source coverage, parse-error ratio, and warnings. Confidence describes evidence coverage and never changes the health score.

New worker results use schema version 4 and require typed inventory, code structure, quality findings, and health score fields. Versions 1 through 3 remain readable, with fields introduced by later versions represented as null by the API. The existing JSONB result table requires no migration. The explicit serializer verifies all score arithmetic and policy-derived fields, keeps the 2 MiB result limit, and excludes raw policy objects, untrusted content, internal paths, commands, secrets, exceptions, and processing tokens.

The policy is assigned scoring policy version 1 in code. A future change that alters weights, penalties, caps, rounding, bands, or confidence semantics must introduce an explicitly versioned policy and preserve the ability to interpret already persisted results. User-configurable weights are not part of this decision.

## Consequences

- Equal typed inputs produce equal ordered score payloads regardless of finding input order.
- Score impacts are inspectable through stable rule codes and occurrence counts.
- Caps and category clamping prevent repeated file findings from creating unbounded penalties.
- A numerical score remains a heuristic onboarding/readiness indicator, not an absolute measure of software quality, security, correctness, or maintainability.
- Adding or reclassifying a quality finding requires an explicit scoring-policy decision and regression tests.
- JSON/Markdown exports, comparisons, historical trends, vulnerability scanning, and AI explanations remain outside Stage 6. ADR 0009 defines the later frontend presentation without changing this scoring policy.
