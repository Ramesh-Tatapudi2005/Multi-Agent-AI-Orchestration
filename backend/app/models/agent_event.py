"""
AgentEvent ORM model — audit log for every workflow step.

WHY THIS FILE EXISTS:
    Every transition in the multi-agent workflow generates an event.
    These events form a complete audit trail: who did what, when,
    and what the result was. This is critical for debugging, compliance,
    and the real-time timeline UI.

RESPONSIBILITIES:
    - Record which agent performed an action
    - Record the event type (started, finished, tool_call, error)
    - Store arbitrary payload data as JSONB
    - Link back to the parent TaskRun

DESIGN DECISIONS:
    - JSONB payload for flexible, queryable event data
    - Index on task_id for fast event retrieval per task
    - Index on created_at for timeline ordering
    - Foreign key with CASCADE delete (delete task → delete events)
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class AgentEvent(Base):
    """
    Audit log entry for a single step in the workflow.

    Attributes:
        task_id: Foreign key to the parent TaskRun.
        agent_name: Name of the agent (planner, researcher, writer, system).
        event_type: Type of event (started, finished, tool_call, error, etc.).
        payload: Arbitrary JSON data associated with the event.
        task_run: Back-reference to the parent TaskRun.
    """

    __tablename__ = "agent_events"

    task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("task_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Parent task run ID",
    )

    agent_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Agent that generated this event (planner, researcher, writer, system)",
    )

    event_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Event type (started, finished, tool_call, tool_result, error)",
    )

    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
        comment="Event payload data (JSON)",
    )

    message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        default=None,
        comment="Human-readable event message",
    )

    # Relationship: back-reference to TaskRun
    task_run: Mapped["TaskRun"] = relationship(
        "TaskRun",
        back_populates="events",
    )

    # Composite indexes for common query patterns
    __table_args__ = (
        Index("ix_agent_events_task_created", "task_id", "created_at"),
        Index("ix_agent_events_agent_type", "agent_name", "event_type"),
    )

    def __repr__(self) -> str:
        return (
            f"<AgentEvent agent={self.agent_name} "
            f"type={self.event_type} task_id={self.task_id}>"
        )


# Import to resolve forward reference
from app.models.task_run import TaskRun  # noqa: E402, F401
