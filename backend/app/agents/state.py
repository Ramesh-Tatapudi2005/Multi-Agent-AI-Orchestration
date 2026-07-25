"""
Shared workflow state — TypedDict for LangGraph state machine.

WHY THIS FILE EXISTS:
    Defines the shape of the shared state that flows between all
    LangGraph nodes (Planner, Researcher, Writer). Every agent reads
    from and writes to this state. Using TypedDict ensures type safety
    across the entire workflow pipeline.

RESPONSIBILITIES:
    - Define the shared state schema as a TypedDict
    - Provide Annotated types for list/dict fields (LangGraph reducers)
    - Document what each field contains and who writes to it

DESIGN DECISIONS:
    - TypedDict over Pydantic model: LangGraph requires TypedDict for state
    - operator.add for messages: appends new messages to existing list
    - task_id and redis_client passed through state for event publishing
    - db_session passed through state for event persistence
"""

from __future__ import annotations

import operator
from typing import Any, Annotated

from typing_extensions import TypedDict


class PlanStep(TypedDict):
    """A single step in the execution plan."""

    step_number: int
    description: str
    agent: str
    tool: str | None
    tool_input: dict[str, Any] | None


class WorkflowState(TypedDict, total=False):
    """
    Shared state flowing through the LangGraph state machine.

    This TypedDict is the single source of truth for all agents.
    Each field is documented with who writes to it and when.

    Fields:
        prompt: Original user prompt (set once at start).
        plan: Execution plan from Planner (written by Planner).
        messages: Message history, appended by each agent.
        tool_results: Results from tool executions (written by Researcher).
        intermediate_data: Shared scratch space for agents.
        final_answer: Generated answer (written by Writer).
        current_agent: Name of the currently executing agent.
        error: Error message if any agent fails.
        task_id: UUID of the TaskRun record (for event persistence).
        redis_client: Async Redis client (for pub/sub events).
        db_session: Async database session (for event persistence).
    """

    # Core workflow data
    prompt: str
    plan: list[PlanStep]
    messages: Annotated[list[dict[str, Any]], operator.add]
    tool_results: dict[str, Any]
    intermediate_data: dict[str, Any]
    final_answer: str | None
    current_agent: str | None
    error: str | None

    # Infrastructure (passed through for event publishing)
    task_id: str
    redis_client: Any  # redis.asyncio.Redis
    db_session: Any  # sqlalchemy.ext.asyncio.AsyncSession
