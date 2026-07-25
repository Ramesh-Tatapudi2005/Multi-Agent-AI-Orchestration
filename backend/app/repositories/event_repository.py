"""
AgentEvent repository — data access for workflow event audit logs.

WHY THIS FILE EXISTS:
    Encapsulates all database operations related to AgentEvent. Events
    are the core audit mechanism — every agent action produces an event
    that is persisted and streamed to the frontend in real-time.

RESPONSIBILITIES:
    - CRUD operations (inherited from BaseRepository)
    - Query events by task_id (ordered by timestamp)
    - Bulk insert events
    - Query events by agent name and type

COMMUNICATES WITH:
    - BaseRepository (inherits CRUD)
    - AgentEvent model (ORM)
    - EventService (called by)
"""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agent_event import AgentEvent
from app.repositories.base import BaseRepository


class EventRepository(BaseRepository[AgentEvent]):
    """Repository for AgentEvent database operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(AgentEvent, session)

    async def create_event(
        self,
        task_id: uuid.UUID,
        agent_name: str,
        event_type: str,
        payload: dict[str, Any] | None = None,
        message: str | None = None,
    ) -> AgentEvent:
        """
        Create a new agent event.

        Args:
            task_id: The parent task run UUID.
            agent_name: Name of the agent (planner, researcher, writer, system).
            event_type: Event type (started, finished, tool_call, error, etc.).
            payload: Optional JSON payload with event details.
            message: Optional human-readable message.

        Returns:
            The created AgentEvent instance.
        """
        return await self.create(
            task_id=task_id,
            agent_name=agent_name,
            event_type=event_type,
            payload=payload or {},
            message=message,
        )

    async def get_events_by_task(
        self,
        task_id: uuid.UUID,
        limit: int = 200,
    ) -> list[AgentEvent]:
        """
        Get all events for a specific task, ordered by creation time.

        Args:
            task_id: The parent task run UUID.
            limit: Maximum number of events to return.

        Returns:
            List of AgentEvent instances ordered chronologically.
        """
        stmt = (
            select(AgentEvent)
            .where(AgentEvent.task_id == task_id)
            .order_by(AgentEvent.created_at.asc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_events_by_agent(
        self,
        task_id: uuid.UUID,
        agent_name: str,
    ) -> list[AgentEvent]:
        """
        Get events for a specific agent within a task.

        Args:
            task_id: The parent task run UUID.
            agent_name: The agent name to filter by.

        Returns:
            List of AgentEvent instances for the specified agent.
        """
        stmt = (
            select(AgentEvent)
            .where(
                AgentEvent.task_id == task_id,
                AgentEvent.agent_name == agent_name,
            )
            .order_by(AgentEvent.created_at.asc())
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
