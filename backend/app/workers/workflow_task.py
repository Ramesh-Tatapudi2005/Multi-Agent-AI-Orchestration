"""
Celery task: run_workflow_task — executes the LangGraph multi-agent workflow.

WHY THIS FILE EXISTS:
    This is the bridge between the FastAPI request and the LangGraph
    execution. When a user submits a prompt, the API enqueues this Celery
    task. The worker picks it up and runs the full Planner → Researcher →
    Writer pipeline, publishing events at each step.

RESPONSIBILITIES:
    - Receive task_id and prompt from the queue
    - Initialize database session for the worker process
    - Run the LangGraph state machine
    - Publish events to Redis pub/sub at each step
    - Update task status in the database (RUNNING → COMPLETED/FAILED)
    - Handle and log all errors

COMMUNICATES WITH:
    - celery_app.py (task registration)
    - agents/graph.py (LangGraph workflow execution)
    - services/event_service.py (event publishing)
    - repositories/task_repository.py (status updates)
    - Redis pub/sub (real-time events)

DESIGN DECISIONS:
    - Sync wrapper around async code (Celery doesn't natively support async)
    - Creates its own database session (worker runs in separate process)
    - Publishes system-level events (workflow_started, workflow_completed)
    - Catches all exceptions to ensure task is marked FAILED, never stuck
"""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

from app.core.logging import get_logger
from app.workers.celery_app import celery_app

logger = get_logger(__name__)


def _run_async(coro: Any) -> Any:
    """Run an async coroutine in a sync context (Celery worker)."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_closed():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


async def _execute_workflow(task_id: str, prompt: str) -> None:
    """
    Execute the full multi-agent workflow asynchronously.

    This function:
    1. Initializes database and Redis connections
    2. Updates task status to RUNNING
    3. Runs the LangGraph state machine
    4. Updates task status to COMPLETED with the final answer
    5. Publishes workflow_completed event

    If any step fails, it catches the error, marks the task as FAILED,
    and publishes a workflow_failed event.
    """
    import redis.asyncio as aioredis

    from app.core.config import get_settings
    from app.database.engine import init_engine, get_engine
    from app.database.session import create_session_factory
    from app.models.task_run import TaskStatus
    from app.repositories.event_repository import EventRepository
    from app.repositories.task_repository import TaskRepository
    from app.services.event_service import publish_event

    settings = get_settings()

    # Initialize database engine (idempotent)
    await init_engine(settings.effective_database_url)

    # Create Redis client for pub/sub
    redis_client = aioredis.from_url(
        settings.effective_redis_url,
        decode_responses=True,
    )

    # Create database session
    session_factory = create_session_factory()

    try:
        async with session_factory() as session:
            task_repo = TaskRepository(session)
            event_repo = EventRepository(session)

            # Update status to RUNNING
            await task_repo.update_status(uuid.UUID(task_id), TaskStatus.RUNNING)
            await session.commit()

            # Publish workflow_started event
            await publish_event(
                redis_client=redis_client,
                task_id=task_id,
                agent_name="system",
                event_type="workflow_started",
                message="Workflow execution started",
            )

            # Persist workflow_started event
            await event_repo.create_event(
                task_id=uuid.UUID(task_id),
                agent_name="system",
                event_type="workflow_started",
                message="Workflow execution started",
            )
            await session.commit()

            # Run LangGraph workflow
            try:
                from app.agents.graph import build_workflow_graph

                graph = build_workflow_graph()
                initial_state = {
                    "prompt": prompt,
                    "plan": [],
                    "messages": [],
                    "tool_results": {},
                    "intermediate_data": {},
                    "final_answer": None,
                    "current_agent": None,
                    "error": None,
                    "task_id": task_id,
                    "redis_client": redis_client,
                    "db_session": session,
                }

                # Execute the graph
                final_state = await graph.ainvoke(initial_state)

                # Extract final answer
                final_answer = final_state.get("final_answer", "No answer generated.")
                error = final_state.get("error")

                if error:
                    # Workflow completed but with an error
                    await task_repo.update_status(
                        uuid.UUID(task_id),
                        TaskStatus.FAILED,
                        error_message=error,
                    )
                    await publish_event(
                        redis_client=redis_client,
                        task_id=task_id,
                        agent_name="system",
                        event_type="workflow_failed",
                        payload={"error": error},
                        message=f"Workflow failed: {error}",
                    )
                    await event_repo.create_event(
                        task_id=uuid.UUID(task_id),
                        agent_name="system",
                        event_type="workflow_failed",
                        payload={"error": error},
                        message=f"Workflow failed: {error}",
                    )
                else:
                    # Workflow completed successfully
                    await task_repo.set_result(uuid.UUID(task_id), final_answer)
                    await publish_event(
                        redis_client=redis_client,
                        task_id=task_id,
                        agent_name="system",
                        event_type="workflow_completed",
                        payload={"result_length": len(final_answer)},
                        message="Workflow completed successfully",
                    )
                    await event_repo.create_event(
                        task_id=uuid.UUID(task_id),
                        agent_name="system",
                        event_type="workflow_completed",
                        message="Workflow completed successfully",
                    )

                await session.commit()

            except Exception as e:
                logger.exception("workflow_execution_failed", task_id=task_id)
                await task_repo.update_status(
                    uuid.UUID(task_id),
                    TaskStatus.FAILED,
                    error_message=str(e),
                )
                await publish_event(
                    redis_client=redis_client,
                    task_id=task_id,
                    agent_name="system",
                    event_type="workflow_failed",
                    payload={"error": str(e)},
                    message=f"Workflow failed: {str(e)}",
                )
                await event_repo.create_event(
                    task_id=uuid.UUID(task_id),
                    agent_name="system",
                    event_type="workflow_failed",
                    payload={"error": str(e)},
                    message=f"Workflow failed: {str(e)}",
                )
                await session.commit()

    except Exception as e:
        logger.exception("workflow_task_critical_failure", task_id=task_id)
        # Attempt to publish failure event even if DB is down
        try:
            await publish_event(
                redis_client=redis_client,
                task_id=task_id,
                agent_name="system",
                event_type="workflow_failed",
                payload={"error": str(e)},
                message=f"Critical failure: {str(e)}",
            )
        except Exception:
            logger.exception("failed_to_publish_failure_event", task_id=task_id)
    finally:
        await redis_client.aclose()


@celery_app.task(
    name="run_workflow_task",
    bind=True,
    max_retries=2,
    default_retry_delay=10,
    soft_time_limit=300,
    time_limit=360,
)
def run_workflow_task(self: Any, task_id: str, prompt: str) -> dict[str, str]:
    """
    Celery task entry point for workflow execution.

    This is a synchronous function that wraps the async workflow
    execution. Celery doesn't natively support async tasks, so we
    use asyncio.run_until_complete() to bridge the gap.

    Args:
        self: Celery task instance (for retries).
        task_id: UUID of the TaskRun record.
        prompt: The user's original prompt.

    Returns:
        Dict with task_id and status.
    """
    logger.info("celery_task_started", task_id=task_id, prompt_length=len(prompt))

    try:
        _run_async(_execute_workflow(task_id, prompt))
        logger.info("celery_task_completed", task_id=task_id)
        return {"task_id": task_id, "status": "completed"}
    except Exception as e:
        logger.exception("celery_task_failed", task_id=task_id)
        # Retry on transient failures
        try:
            self.retry(exc=e)
        except self.MaxRetriesExceededError:
            logger.error("celery_max_retries_exceeded", task_id=task_id)
            return {"task_id": task_id, "status": "failed", "error": str(e)}
        return {"task_id": task_id, "status": "failed", "error": str(e)}
