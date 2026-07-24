"""Pure deterministic helpers for repository health scoring."""

from repolens_api.scoring.contracts import (
    CategorySummaryCode,
    HealthBandPolicy,
)
from repolens_api.scoring.errors import InvalidScoringPolicy


def round_half_up(numerator: int, denominator: int) -> int:
    """Round one non-negative rational value half-up using integer arithmetic."""
    if numerator < 0 or denominator <= 0:
        raise InvalidScoringPolicy
    return (numerator * 2 + denominator) // (denominator * 2)


def clamp_score(value: int) -> int:
    """Clamp one category or overall score to the inclusive 0-100 range."""
    return min(100, max(0, value))


def category_summary_code(penalty_total: int) -> CategorySummaryCode:
    """Classify a category's total applied penalty."""
    if penalty_total == 0:
        return CategorySummaryCode.NO_PENALTIES
    if penalty_total <= 20:
        return CategorySummaryCode.LIMITED_PENALTIES
    if penalty_total <= 50:
        return CategorySummaryCode.SUBSTANTIAL_PENALTIES
    return CategorySummaryCode.CRITICAL_PENALTIES


def health_band_for_score(
    score: int,
    bands: tuple[HealthBandPolicy, ...],
) -> HealthBandPolicy:
    """Return the one inclusive policy band containing the score."""
    for band in bands:
        if band.minimum_score <= score <= band.maximum_score:
            return band
    raise InvalidScoringPolicy
