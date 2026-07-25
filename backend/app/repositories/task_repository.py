"""
TaskRun repository — data access for workflow task records.

WHY THIS FILE EXISTS:
    Encapsulates all database operations related to TaskRun. The service
    layer calls these methods instead of writing raw queries. This makes
    the service layer testable (mock this class) and keeps SQL concerns
    contained in one place.

RESPONSIBILITIES:
    - CRUD operations (inherited from BaseRepository)
    - Update task status
    - Set task result on completion
    - Query tasks by status

COMMUNICATES WITH:
    - BaseRepository (inherits CRUD)
    - TaskRun model (ORM)
    - TaskService (called by)
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task_run import TaskRun, TaskStatus
from app.repositories.base import BaseRepository


class TaskRepository(BaseRepository[TaskRun]):
    """Repository for TaskRun database operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(TaskRun, session)

    async def create_task(self, prompt: str) -> TaskRun:
        """
        Create a new task run with PENDING status.

        Args:
            prompt: The user's original prompt.

        Returns:
            The created TaskRun instance.
        """
        return await self.create(prompt=prompt, status=TaskStatus.PENDING)

    async def update_status(
        self,
        task_id: uuid.UUID,
        status: TaskStatus,
        error_message: str | None = None,
    ) -> TaskRun | None:
        """
        Update the status of a task run.

        Args:
            task_id: The task UUID.
            status: New status value.
            error_message: Optional error message (for FAILED status).

        Returns:
            The updated TaskRun, or None if not found.
        """
        kwargs: dict[str, object] = {"status": status}
        if error_message is not None:
            kwargs["error_message"] = error_message
        return await self.update(task_id, **kwargs)

    async def set_result(
        self,
        task_id: uuid.UUID,
        result: str,
    ) -> TaskRun | None:
        """
        Set the final result and mark task as COMPLETED.

        Args:
            task_id: The task UUID.
            result: The final generated answer.

        Returns:
            The updated TaskRun, or None if not found.
        """
        return await self.update(
            task_id,
            final_result=result,
            status=TaskStatus.COMPLETED,
        )

    async def get_by_status(
        self,
        status: TaskStatus,
        limit: int = 50,
    ) -> list[TaskRun]:
        """
        Query tasks by status.

        Args:
            status: The status to filter by.
            limit: Maximum number of results.

        Returns:
            List of TaskRun instances matching the status.
        """
        stmt = (
            select(TaskRun)
            .where(TaskRun.status == status)
            .order_by(TaskRun.created_at.desc())
            .limit(limit)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
