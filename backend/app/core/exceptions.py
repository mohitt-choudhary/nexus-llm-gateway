from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse


class NexusError(Exception):
    """Base exception for NEXUS gateway errors."""

    def __init__(self, message: str, status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class ConfigurationError(NexusError):
    """Raised when required configuration is missing or invalid."""

    def __init__(self, message: str):
        super().__init__(message, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ProviderNotFoundError(NexusError):
    """Raised when an unsupported provider is requested."""

    def __init__(self, provider: str):
        super().__init__(
            f"Unsupported provider: '{provider}'.",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class ProviderNotConfiguredError(NexusError):
    """Raised when a provider's API key is not configured."""

    def __init__(self, provider: str):
        super().__init__(
            f"Provider '{provider}' is not configured (missing API key).",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )


class ProviderTimeoutError(NexusError):
    """Raised when an upstream provider request times out."""

    def __init__(self, provider: str, timeout_seconds: float):
        super().__init__(
            f"Provider '{provider}' timed out after {timeout_seconds}s.",
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
        )


class ProviderAPIError(NexusError):
    """Raised when an upstream provider returns an error."""

    def __init__(self, provider: str, detail: str):
        super().__init__(
            f"Provider '{provider}' error: {detail}",
            status_code=status.HTTP_502_BAD_GATEWAY,
        )


class RoutingError(NexusError):
    """Raised when no eligible provider can be selected or routing config is invalid."""

    def __init__(self, message: str, status_code: int = status.HTTP_503_SERVICE_UNAVAILABLE):
        super().__init__(message, status_code=status_code)


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers on the FastAPI application."""

    @app.exception_handler(NexusError)
    async def nexus_error_handler(request: Request, exc: NexusError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", None)
        content: dict[str, str] = {"error": exc.message}
        if request_id:
            content["request_id"] = request_id
        headers: dict[str, str] = {}
        retry_after = getattr(exc, "retry_after_seconds", None)
        if retry_after is not None:
            headers["Retry-After"] = str(retry_after)
        return JSONResponse(
            status_code=exc.status_code,
            content=content,
            headers=headers,
        )
