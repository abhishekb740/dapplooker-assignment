from __future__ import annotations

from typing import Any


class APIException(Exception):
    """Base application exception mapped to HTTP responses."""

    def __init__(
        self,
        *,
        message: str,
        status_code: int = 400,
        code: str = "bad_request",
        details: dict[str, Any] | None = None,
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details or {}
        super().__init__(message)


class ExternalServiceError(APIException):
    def __init__(self, service: str, message: str, *, status_code: int = 502) -> None:
        super().__init__(
            message=f"{service} error: {message}",
            status_code=status_code,
            code="external_service_error",
            details={"service": service},
        )


class ResourceNotFoundError(APIException):
    def __init__(self, resource: str) -> None:
        super().__init__(message=f"{resource} not found", status_code=404, code="not_found")


class AIProviderError(APIException):
    def __init__(self, message: str) -> None:
        super().__init__(
            message=f"AI provider error: {message}",
            status_code=502,
            code="ai_provider_error",
        )


class RateLimitedError(APIException):
    def __init__(self, service: str) -> None:
        super().__init__(
            message=f"Rate limited by {service}; please retry later",
            status_code=429,
            code="rate_limited",
            details={"service": service},
        )


class ValidationDomainError(APIException):
    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(message=message, status_code=422, code="domain_validation_error", details=details)
