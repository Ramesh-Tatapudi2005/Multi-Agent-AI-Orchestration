"""
Task REST API endpoints.

WHY THIS FILE EXISTS:
    Exposes the task management API. The frontend calls these endpoints
    to create tasks and query their status. This is the thin HTTP layer
    that delegates all logic to TaskService.

RESPONSIBILITIES:
    - POST /api/tasks — create a new task (returns task_id immediately)
    - GET /api/tasks/{task_id} — get task status with events
    - GET /api/tasks — list recent tasks

COMMUNICATES WITH:
    - TaskService (business logic)
    - FastAPI DI (database session injection)
    - Pydantic schemas (request/response validation)
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, status

from app.core.dependencies import DbSessionDep
from app.schemas.task import (
    TaskCreateRequest,
    TaskCreateResponse,
    TaskListResponse,
    TaskStatusResponse,
)
from app.services.task_service import TaskService

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.post(
    "",
    response_model=TaskCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new task",
    description=(
        "Submit a prompt for multi-agent processing. "
        "Returns immediately with a task_id. "
        "Connect via WebSocket at /api/ws/{task_id} for live updates."
    ),
)
async def create_task(
    request: TaskCreateRequest,
    session: DbSessionDep,
) -> TaskCreateResponse:
    """
    Create a new task and enqueue it for async processing.

    The endpoint returns immediately with a task_id.
    The workflow executes asynchronously via Celery.
    Connect to the WebSocket endpoint for real-time events.
    """
    service = TaskService(session)
    return await service.create_task(prompt=request.prompt)


@router.get(
    "/{task_id}",
    response_model=TaskStatusResponse,
    summary="Get task status",
    description="Retrieve the current status of a task including all agent events.",
)
async def get_task_status(
    task_id: uuid.UUID,
    session: DbSessionDep,
) -> TaskStatusResponse:
    """
    Get the status of a task with its complete event audit trail.

    Returns the task details, current status, final result (if completed),
    and a chronological list of all agent events.
    """
    service = TaskService(session)
    return await service.get_task_status(task_id)


@router.get(
    "",
    response_model=TaskListResponse,
    summary="List recent tasks",
    description="Retrieve a list of recent tasks ordered by creation time.",
)
async def list_tasks(
    session: DbSessionDep,
    limit: int = 50,
) -> TaskListResponse:
    """List recent tasks with pagination."""
    service = TaskService(session)
    tasks = await service.list_tasks(limit=limit)
    return TaskListResponse(tasks=tasks, total=len(tasks))
