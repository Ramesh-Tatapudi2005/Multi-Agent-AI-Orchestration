"""
Task orchestration service — business logic for task management.

WHY THIS FILE EXISTS:
    Orchestrates the creation of tasks, enqueuing of Celery jobs,
    and retrieval of task status. The API route layer calls this
    service — it never touches repositories directly.

RESPONSIBILITIES:
    - Create task records in the database
    - Trigger async Celery workflows
    - Retrieve task status with events
    - Coordinate between TaskRepository and Celery

COMMUNICATES WITH:
    - TaskRepository (data access)
    - Celery (enqueue workflow tasks)
    - API routes (called by)

DESIGN DECISIONS:
    - Service receives repository via constructor (DI)
    - Returns Pydantic schemas, not ORM models
    - Handles NotFoundError for missing tasks
    - Celery task is imported lazily to avoid circular imports
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.core.logging import get_logger
from app.models.task_run import TaskStatus
from app.repositories.task_repository import TaskRepository
from app.schemas.task import TaskCreateResponse, TaskStatusResponse

logger = get_logger(__name__)


class TaskService:
    """Service layer for task lifecycle management."""

    def __init__(self, session: AsyncSession) -> None:
        """
        Initialize with a database session.

        The session is used to create a TaskRepository instance.
        This allows the service to be instantiated per-request with
        the request-scoped session.

        Args:
            session: Async database session from FastAPI DI.
        """
        self._repo = TaskRepository(session)
        self._session = session

    async def create_task(self, prompt: str) -> TaskCreateResponse:
        """
        Create a new task and enqueue it for async processing.

        Flow:
        1. Create TaskRun record in DB (status=PENDING)
        2. Commit the transaction so the Celery worker can see it
        3. Enqueue Celery task with the task_id and prompt
        4. Return task_id to the caller

        Args:
            prompt: The user's prompt to process.

        Returns:
            TaskCreateResponse with the generated task_id.
        """
        # 1. Create database record
        task = await self._repo.create_task(prompt=prompt)
        await self._session.commit()

        task_id = str(task.id)

        # 2. Enqueue Celery workflow task
        try:
            from app.workers.workflow_task import run_workflow_task

            run_workflow_task.delay(task_id, prompt)
            logger.info(
                "task_enqueued",
                task_id=task_id,
                prompt_length=len(prompt),
            )
        except Exception as e:
            # If Celery is unavailable, mark task as FAILED
            logger.error("celery_enqueue_failed", task_id=task_id, error=str(e))
            await self._repo.update_status(
                task.id,
                TaskStatus.FAILED,
                error_message=f"Failed to enqueue task: {str(e)}",
            )
            await self._session.commit()

        return TaskCreateResponse(
            task_id=task.id,
            status=task.status.value,
        )

    async def get_task_status(self, task_id: uuid.UUID) -> TaskStatusResponse:
        """
        Retrieve the current status of a task with its events.

        Args:
            task_id: The UUID of the task to query.

        Returns:
            TaskStatusResponse with full task details and events.

        Raises:
            NotFoundError: If the task does not exist.
        """
        task = await self._repo.get_by_id(task_id)
        if task is None:
            raise NotFoundError(resource="TaskRun", resource_id=str(task_id))

        return TaskStatusResponse.model_validate(task)

    async def list_tasks(self, limit: int = 50) -> list[TaskStatusResponse]:
        """
        List recent tasks.

        Args:
            limit: Maximum number of tasks to return.

        Returns:
            List of TaskStatusResponse objects.
        """
        tasks = await self._repo.list_all(limit=limit)
        return [TaskStatusResponse.model_validate(t) for t in tasks]
