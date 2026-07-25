"""
TaskRun ORM model — represents a single workflow execution.

WHY THIS FILE EXISTS:
    Persists every workflow invocation. When a user submits a prompt,
    a TaskRun record is created (status=PENDING). As the workflow
    progresses, status transitions through RUNNING → COMPLETED/FAILED.

RESPONSIBILITIES:
    - Store the original prompt
    - Track workflow status (PENDING → RUNNING → COMPLETED/FAILED)
    - Store the final result when the workflow completes
    - Maintain a one-to-many relationship with AgentEvent

DESIGN DECISIONS:
    - Enum for status ensures only valid transitions
    - Text type for prompt and final_result (no arbitrary length limits)
    - Relationship to AgentEvent enables eager-loading the full audit trail
"""

from __future__ import annotations

import enum

from sqlalchemy import Enum, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class TaskStatus(str, enum.Enum):
    """Workflow execution status."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class TaskRun(Base):
    """
    Represents a single workflow execution triggered by a user prompt.

    Attributes:
        prompt: The original user prompt that initiated the workflow.
        status: Current execution status (PENDING, RUNNING, COMPLETED, FAILED).
        final_result: The generated answer after workflow completion.
        events: List of AgentEvent records associated with this task.
    """

    __tablename__ = "task_runs"

    prompt: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Original user prompt",
    )

    status: Mapped[TaskStatus] = mapped_column(
        Enum(TaskStatus, name="task_status", create_constraint=True),
        default=TaskStatus.PENDING,
        server_default=TaskStatus.PENDING.value,
        nullable=False,
        index=True,
        comment="Current workflow status",
    )

    final_result: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        default=None,
        comment="Final generated answer",
    )

    error_message: Mapped[str | None] = mapped_column(
        String(2000),
        nullable=True,
        default=None,
        comment="Error message if workflow failed",
    )

    # Relationship: one TaskRun has many AgentEvents
    events: Mapped[list["AgentEvent"]] = relationship(
        "AgentEvent",
        back_populates="task_run",
        cascade="all, delete-orphan",
        order_by="AgentEvent.created_at",
        lazy="selectin",  # Eager load events with task
    )

    def __repr__(self) -> str:
        return f"<TaskRun id={self.id} status={self.status.value}>"


# Import here to resolve forward reference for relationship
from app.models.agent_event import AgentEvent  # noqa: E402, F401
