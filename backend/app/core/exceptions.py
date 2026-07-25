"""
Custom exception hierarchy and FastAPI exception handlers.

WHY THIS FILE EXISTS:
    A unified exception hierarchy lets us catch errors at specific granularity
    levels. FastAPI exception handlers translate these into structured HTTP
    error responses, so the frontend always gets consistent error payloads.

RESPONSIBILITIES:
    - Define application-specific exception classes
    - Register FastAPI exception handlers
    - Map exceptions to HTTP status codes and error payloads

DESIGN DECISIONS:
    - All custom exceptions inherit from AppError (single catch point)
    - Each exception carries a machine-readable `error_code` for the frontend
    - Exception handlers log the error and return JSON, never HTML
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.logging import get_logger

logger = get_logger(__name__)


# =============================================================================
# Exception Hierarchy
# =============================================================================


class AppError(Exception):
    """Base exception for all application errors."""

    def __init__(
        self,
        message: str = "An unexpected error occurred",
        error_code: str = "INTERNAL_ERROR",
        status_code: int = 500,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details or {}


class NotFoundError(AppError):
    """Resource not found."""

    def __init__(self, resource: str, resource_id: str) -> None:
        super().__init__(
            message=f"{resource} with id '{resource_id}' not found",
            error_code="NOT_FOUND",
            status_code=404,
            details={"resource": resource, "id": resource_id},
        )


class ValidationError(AppError):
    """Input validation failed."""

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
            status_code=422,
            details=details or {},
        )


class LLMError(AppError):
    """LLM provider failure (OpenAI, Groq, etc.)."""

    def __init__(self, message: str = "LLM service unavailable", provider: str = "") -> None:
        super().__init__(
            message=message,
            error_code="LLM_ERROR",
            status_code=502,
            details={"provider": provider},
        )


class ToolError(AppError):
    """Agent tool execution failure."""

    def __init__(self, tool_name: str, message: str = "Tool execution failed") -> None:
        super().__init__(
            message=message,
            error_code="TOOL_ERROR",
            status_code=500,
            details={"tool": tool_name},
        )


class DatabaseError(AppError):
    """Database connection or query failure."""

    def __init__(self, message: str = "Database operation failed") -> None:
        super().__init__(
            message=message,
            error_code="DATABASE_ERROR",
            status_code=503,
        )


class BrokerError(AppError):
    """Redis / Celery broker failure."""

    def __init__(self, message: str = "Message broker unavailable") -> None:
        super().__init__(
            message=message,
            error_code="BROKER_ERROR",
            status_code=503,
        )


# =============================================================================
# FastAPI Exception Handlers
# =============================================================================


def register_exception_handlers(app: FastAPI) -> None:
    """Register all custom exception handlers on the FastAPI app."""

    @app.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        logger.error(
            "application_error",
            error_code=exc.error_code,
            message=exc.message,
            details=exc.details,
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": True,
                "error_code": exc.error_code,
                "message": exc.message,
                "details": exc.details,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_exception", error=str(exc))
        return JSONResponse(
            status_code=500,
            content={
                "error": True,
                "error_code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred",
                "details": {},
            },
        )
