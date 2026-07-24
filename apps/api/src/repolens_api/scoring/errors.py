"""Safe fatal failures for deterministic repository scoring."""

from enum import StrEnum


class ScoringErrorCode(StrEnum):
    """Machine-readable fatal scoring classifications."""

    SCORING_FAILED = "scoring_failed"
    SCORING_TIMEOUT = "scoring_timeout"
    SCORING_LIMIT_EXCEEDED = "scoring_limit_exceeded"
    INVALID_SCORING_POLICY = "invalid_scoring_policy"
    INVALID_SCORING_INPUT = "invalid_scoring_input"


class ScoringError(Exception):
    """Base fatal scoring error with fixed public text."""

    code = ScoringErrorCode.SCORING_FAILED
    public_message = "Repository health scoring failed."

    def __init__(self) -> None:
        super().__init__(self.public_message)


class ScoringFailed(ScoringError):
    """Classify an unexpected scoring failure."""


class ScoringTimeout(ScoringError):
    """Stop scoring after its monotonic deadline."""

    code = ScoringErrorCode.SCORING_TIMEOUT
    public_message = "Repository health scoring exceeded the allowed time."


class ScoringLimitExceeded(ScoringError):
    """Reject a scoring operation that exceeds an allowed bound."""

    code = ScoringErrorCode.SCORING_LIMIT_EXCEEDED
    public_message = "Repository health scoring exceeds an allowed limit."


class InvalidScoringPolicy(ScoringError):
    """Reject an inconsistent scoring policy."""

    code = ScoringErrorCode.INVALID_SCORING_POLICY
    public_message = "Repository health scoring policy is invalid."


class InvalidScoringInput(ScoringError):
    """Reject unsafe or inconsistent scoring input."""

    code = ScoringErrorCode.INVALID_SCORING_INPUT
    public_message = "Repository health scoring input is invalid."
