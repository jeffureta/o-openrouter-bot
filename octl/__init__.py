"""o-openrouter-bot (octl) package: strictly $0 OpenRouter free-model CLI."""

from __future__ import annotations

from typing import Any

__version__ = "1.0.0"

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_COST_POLICY_BLOCKED = 2
EXIT_AUTH_MISSING = 3
EXIT_RATE_LIMITED = 4
EXIT_MODEL_UNAVAILABLE = 5
EXIT_NETWORK_ERROR = 6


class OctlError(Exception):
    """Base error for octl with deterministic exit code and machine-readable code."""

    exit_code: int = EXIT_ERROR
    error_code: str = "ERROR"

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "error": self.error_code,
            "message": self.message,
            "exit_code": self.exit_code,
            "details": self.details,
        }


class CostPolicyBlockedError(OctlError):
    exit_code = EXIT_COST_POLICY_BLOCKED
    error_code = "COST_POLICY_BLOCKED"


class AuthMissingError(OctlError):
    exit_code = EXIT_AUTH_MISSING
    error_code = "AUTH_MISSING"


class RateLimitedError(OctlError):
    exit_code = EXIT_RATE_LIMITED
    error_code = "RATE_LIMITED"


class ModelUnavailableError(OctlError):
    exit_code = EXIT_MODEL_UNAVAILABLE
    error_code = "MODEL_UNAVAILABLE"


class NetworkError(OctlError):
    exit_code = EXIT_NETWORK_ERROR
    error_code = "NETWORK_ERROR"
