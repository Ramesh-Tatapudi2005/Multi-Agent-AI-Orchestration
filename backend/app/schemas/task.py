"""
Pydantic v2 schemas for Task API requests and responses.

WHY THIS FILE EXISTS:
    Defines the exact shape of data flowing in/out of the Task endpoints.
    FastAPI uses these for automatic request validation, response
    serialization, and OpenAPI documentation generation.

RESPONSIBILITIES:
    - Validate incoming task creation requests
    - Serialize task responses with status and events
    - Ensure prompt is non-empty and within reasonable length

DESIGN DECISIONS:
    - Separate request and response schemas (never expose ORM models directly)
    - model_config with from_attributes=True for ORM → Pydantic conversion
    - UUID serialized as string in responses for JSON compatibility
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.schemas.event import AgentEventResponse


class TaskCreateRequest(BaseModel):
    """Request body for creating a new task."""

    prompt: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="The user prompt to process through the multi-agent workflow",
        examples=["What is the weather in London and how does it compare to Paris?"],
    )

    @field_validator("prompt")
    @classmethod
    def prompt_must_not_be_blank(cls, v: str) -> str:
        """Ensure prompt is not just whitespace."""
        if not v.strip():
            raise ValueError("Prompt cannot be empty or whitespace only")
        return v.strip()


class TaskCreateResponse(BaseModel):
    """Response body after creating a new task."""

    task_id: uuid.UUID = Field(
        ...,
        description="Unique identifier for the created task",
    )
    status: str = Field(
        default="PENDING",
        description="Initial task status",
    )
    message: str = Field(
        default="Task created successfully. Connect via WebSocket for live updates.",
        description="Human-readable confirmation message",
    )

    model_config = {"from_attributes": True}


class TaskStatusResponse(BaseModel):
    """Response body for task status queries."""

    id: uuid.UUID = Field(..., description="Task UUID")
    prompt: str = Field(..., description="Original user prompt")
    status: str = Field(..., description="Current workflow status")
    final_result: str | None = Field(
        None,
        description="Final generated answer (null if not yet completed)",
    )
    error_message: str | None = Field(
        None,
        description="Error message if workflow failed",
    )
    created_at: datetime = Field(..., description="Task creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    events: list[AgentEventResponse] = Field(
        default_factory=list,
        description="Chronological list of agent events",
    )

    model_config = {"from_attributes": True}


class TaskListResponse(BaseModel):
    """Response body for listing tasks."""

    tasks: list[TaskStatusResponse] = Field(
        default_factory=list,
        description="List of task summaries",
    )
    total: int = Field(0, description="Total number of tasks")
