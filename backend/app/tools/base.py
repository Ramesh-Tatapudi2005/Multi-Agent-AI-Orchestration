"""
Base tool class with Pydantic validation and error handling.

WHY THIS FILE EXISTS:
    Provides a consistent interface for all agent tools. Every tool
    inherits from BaseTool and gets input validation, error wrapping,
    timeout handling, and structured logging for free.

RESPONSIBILITIES:
    - Define the tool interface (name, description, input schema, execute)
    - Validate inputs against Pydantic schema
    - Wrap all errors in ToolError
    - Provide timeout protection
    - Log tool invocations for debugging

DESIGN DECISIONS:
    - Abstract base class enforces consistent interface
    - Pydantic schema for input validation (fail-fast)
    - Timeout via asyncio.wait_for (prevent hung tools)
    - ToolError carries tool name for debugging
"""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from typing import Any, ClassVar

from pydantic import BaseModel

from app.core.exceptions import ToolError
from app.core.logging import get_logger

logger = get_logger(__name__)


class BaseTool(ABC):
    """
    Abstract base class for all agent tools.

    Subclasses must implement:
    - name: Tool identifier
    - description: Human-readable description
    - input_schema: Pydantic model for input validation
    - _execute: The actual tool logic

    Usage:
        class WeatherTool(BaseTool):
            name = "weather"
            description = "Get current weather for a city"
            input_schema = WeatherInput

            async def _execute(self, validated_input: WeatherInput) -> dict:
                ...
    """

    name: ClassVar[str]
    description: ClassVar[str]
    input_schema: ClassVar[type[BaseModel]]
    timeout_seconds: ClassVar[int] = 30  # Default 30-second timeout

    async def run(self, **kwargs: Any) -> dict[str, Any]:
        """
        Execute the tool with validation, error handling, and timeout.

        This is the public interface. It:
        1. Validates input against the Pydantic schema
        2. Executes the tool with timeout protection
        3. Wraps any errors in ToolError
        4. Logs the invocation

        Args:
            **kwargs: Tool input parameters.

        Returns:
            Dict with tool results.

        Raises:
            ToolError: If validation fails, execution fails, or timeout occurs.
        """
        # 1. Validate input
        try:
            validated = self.input_schema(**kwargs)
        except Exception as e:
            logger.warning(
                "tool_validation_failed",
                tool=self.name,
                error=str(e),
                inputs=kwargs,
            )
            raise ToolError(
                tool_name=self.name,
                message=f"Input validation failed: {str(e)}",
            ) from e

        # 2. Execute with timeout
        try:
            logger.info(
                "tool_executing",
                tool=self.name,
                input=validated.model_dump(),
            )
            result = await asyncio.wait_for(
                self._execute(validated),
                timeout=self.timeout_seconds,
            )
            logger.info(
                "tool_completed",
                tool=self.name,
                result_keys=list(result.keys()) if isinstance(result, dict) else None,
            )
            return result

        except asyncio.TimeoutError:
            logger.error("tool_timeout", tool=self.name, timeout=self.timeout_seconds)
            raise ToolError(
                tool_name=self.name,
                message=f"Tool timed out after {self.timeout_seconds} seconds",
            )
        except ToolError:
            raise  # Re-raise ToolError as-is
        except Exception as e:
            logger.exception("tool_execution_failed", tool=self.name)
            raise ToolError(
                tool_name=self.name,
                message=f"Execution failed: {str(e)}",
            ) from e

    @abstractmethod
    async def _execute(self, validated_input: BaseModel) -> dict[str, Any]:
        """
        Execute the tool logic with validated input.

        Subclasses implement this method with their specific logic.

        Args:
            validated_input: Validated Pydantic model instance.

        Returns:
            Dict with tool results.
        """
        ...
