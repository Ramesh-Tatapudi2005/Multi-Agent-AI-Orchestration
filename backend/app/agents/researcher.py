"""
Researcher Agent — executes plan steps by invoking tools.

WHY THIS FILE EXISTS:
    The second agent in the pipeline. It takes the plan from the Planner
    and executes each step by calling the appropriate tool. It aggregates
    all tool results into the shared state for the Writer to consume.

RESPONSIBILITIES:
    - Iterate over plan steps
    - Invoke the appropriate tool for each step
    - Aggregate results into tool_results
    - Publish events for each tool invocation (started/completed)
    - Handle tool failures gracefully

COMMUNICATES WITH:
    - WorkflowState (reads plan, writes tool_results)
    - Tool Registry (dispatches to weather, web_search, calculator)
    - Redis pub/sub (publishes events)
    - EventRepository (persists events)

DESIGN DECISIONS:
    - Sequential execution of plan steps (could be parallelized later)
    - Each tool failure is captured but doesn't stop the workflow
    - Tool results are keyed by step_number for deterministic access
    - Rich events for each tool call (started, completed, error)
"""

from __future__ import annotations

import uuid
from typing import Any

from app.agents.state import WorkflowState
from app.core.logging import get_logger
from app.services.event_service import publish_event

logger = get_logger(__name__)


async def _publish_and_persist_event(
    state: WorkflowState,
    agent_name: str,
    event_type: str,
    payload: dict[str, Any] | None = None,
    message: str | None = None,
) -> None:
    """Publish event to Redis and persist to database."""
    task_id = state.get("task_id", "")
    redis_client = state.get("redis_client")
    db_session = state.get("db_session")

    if redis_client:
        await publish_event(
            redis_client=redis_client,
            task_id=task_id,
            agent_name=agent_name,
            event_type=event_type,
            payload=payload,
            message=message,
        )

    if db_session:
        from app.repositories.event_repository import EventRepository

        event_repo = EventRepository(db_session)
        await event_repo.create_event(
            task_id=uuid.UUID(task_id),
            agent_name=agent_name,
            event_type=event_type,
            payload=payload,
            message=message,
        )
        await db_session.commit()


async def researcher_node(state: WorkflowState) -> dict[str, Any]:
    """
    LangGraph node: Researcher Agent.

    Executes each step in the plan by invoking the appropriate tool.
    Aggregates results into tool_results for the Writer agent.

    Args:
        state: Current workflow state (must contain plan).

    Returns:
        Partial state update with tool_results, messages, and current_agent.
    """
    plan = state.get("plan", [])
    logger.info("researcher_started", plan_steps=len(plan))

    # Publish start event
    await _publish_and_persist_event(
        state,
        agent_name="researcher",
        event_type="started",
        payload={"plan_steps": len(plan)},
        message="Researcher agent started — executing plan steps...",
    )

    tool_results: dict[str, Any] = {}
    messages: list[dict[str, Any]] = []

    # Import tool registry
    from app.tools import TOOL_REGISTRY

    for step in plan:
        step_num = step.get("step_number", 0)
        description = step.get("description", "Unknown step")
        tool_name = step.get("tool")
        tool_input = step.get("tool_input", {})

        logger.info(
            "researcher_executing_step",
            step=step_num,
            tool=tool_name,
            description=description,
        )

        if tool_name and tool_name in TOOL_REGISTRY:
            # Publish tool_started event
            await _publish_and_persist_event(
                state,
                agent_name="researcher",
                event_type="tool_started",
                payload={
                    "step": step_num,
                    "tool": tool_name,
                    "input": tool_input,
                },
                message=f"Running {tool_name} tool: {description}",
            )

            try:
                tool = TOOL_REGISTRY[tool_name]
                result = await tool.run(**(tool_input or {}))

                tool_results[f"step_{step_num}_{tool_name}"] = result

                # Publish tool_completed event
                await _publish_and_persist_event(
                    state,
                    agent_name="researcher",
                    event_type="tool_completed",
                    payload={
                        "step": step_num,
                        "tool": tool_name,
                        "result_summary": _summarize_result(result),
                    },
                    message=f"{tool_name} tool completed for step {step_num}",
                )

                messages.append({
                    "role": "researcher",
                    "content": f"Step {step_num} ({tool_name}): completed successfully",
                })

            except Exception as e:
                error_msg = f"Tool '{tool_name}' failed: {str(e)}"
                logger.error(
                    "researcher_tool_failed",
                    step=step_num,
                    tool=tool_name,
                    error=str(e),
                )

                tool_results[f"step_{step_num}_{tool_name}"] = {
                    "error": error_msg,
                }

                # Publish tool_error event
                await _publish_and_persist_event(
                    state,
                    agent_name="researcher",
                    event_type="tool_error",
                    payload={
                        "step": step_num,
                        "tool": tool_name,
                        "error": str(e),
                    },
                    message=f"{tool_name} tool failed: {str(e)}",
                )

                messages.append({
                    "role": "researcher",
                    "content": f"Step {step_num} ({tool_name}): {error_msg}",
                })

        elif tool_name:
            # Unknown tool
            msg = f"Tool '{tool_name}' not found in registry"
            logger.warning("researcher_unknown_tool", tool=tool_name)
            tool_results[f"step_{step_num}_{tool_name}"] = {"error": msg}
            messages.append({"role": "researcher", "content": f"Step {step_num}: {msg}"})

        else:
            # No tool needed — just a description step
            tool_results[f"step_{step_num}_info"] = {"description": description}
            messages.append({
                "role": "researcher",
                "content": f"Step {step_num}: {description} (no tool needed)",
            })

    logger.info("researcher_completed", results_count=len(tool_results))

    # Publish completion event
    await _publish_and_persist_event(
        state,
        agent_name="researcher",
        event_type="finished",
        payload={"results_count": len(tool_results)},
        message=f"Researcher finished — gathered {len(tool_results)} result(s)",
    )

    return {
        "tool_results": tool_results,
        "messages": messages,
        "current_agent": "researcher",
    }


def _summarize_result(result: dict[str, Any]) -> str:
    """Create a brief summary of a tool result for event payload."""
    if "error" in result:
        return f"Error: {result['error'][:100]}"
    if "city" in result:
        return f"Weather for {result.get('city')}: {result.get('conditions', 'N/A')}"
    if "results_count" in result:
        return f"Found {result['results_count']} search results"
    if "result" in result:
        return f"Result: {result['result']}"
    return str(result)[:100]
