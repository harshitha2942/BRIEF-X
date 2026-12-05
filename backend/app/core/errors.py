from typing import Any, Dict, Optional


class BriefReadyError(Exception):
    """Base application exception with safe public message and HTTP status."""

    def __init__(
        self,
        message: str,
        status_code: int = 400,
        code: str = "BAD_REQUEST",
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details or {}


class AuthenticationError(BriefReadyError):
    def __init__(self, message: str = "Invalid authentication credentials.") -> None:
        super().__init__(message=message, status_code=401, code="UNAUTHORIZED")


class ForbiddenError(BriefReadyError):
    def __init__(self, message: str = "You do not have access to this resource.") -> None:
        super().__init__(message=message, status_code=403, code="FORBIDDEN")


class NotFoundError(BriefReadyError):
    def __init__(self, message: str = "Requested resource was not found.") -> None:
        super().__init__(message=message, status_code=404, code="NOT_FOUND")


class ValidationFailureError(BriefReadyError):
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(
            message=message,
            status_code=422,
            code="VALIDATION_ERROR",
            details=details,
        )


class AIProviderUnavailableError(BriefReadyError):
    def __init__(
        self,
        message: str = "AI analysis provider is currently unavailable. Your original request has been preserved.",
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=503,
            code="AI_PROVIDER_UNAVAILABLE",
            details=details,
        )


class AIResponseValidationError(BriefReadyError):
    def __init__(
        self,
        message: str = "AI provider returned an invalid structured response. Your original request has been preserved.",
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            message=message,
            status_code=502,
            code="AI_RESPONSE_INVALID",
            details=details,
        )
