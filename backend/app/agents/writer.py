"""
Writer Agent — synthesizes all gathered information into a final answer.

WHY THIS FILE EXISTS:
    The final agent in the pipeline. It reads all tool results and
    intermediate data from the shared state and produces a comprehensive,
    well-structured final answer using the LLM.

RESPONSIBILITIES:
    - Read all tool results from the Researcher
    - Synthesize information into a coherent answer
    - Write the final_answer to shared state
    - Publish writer_started / writer_finished events

COMMUNICATES WITH:
    - LLM (OpenAI or Groq via LangChain)
    - WorkflowState (reads tool_results, writes final_answer)
    - Redis pub/sub (publishes events)
    - EventRepository (persists events)

DESIGN DECISIONS:
    - System prompt instructs LLM to be comprehensive and cite sources
    - All tool results formatted as context for the LLM
    - Fallback: if LLM fails, concatenate raw tool results
    - Error in Writer marks the state error field
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from app.agents.state import WorkflowState
from app.core.logging import get_logger
from app.services.event_service import publish_event

logger = get_logger(__name__)

WRITER_SYSTEM_PROMPT = """You are a Writer Agent in a multi-agent AI system.

Your job is to synthesize all the research data into a comprehensive, well-structured answer.

You will receive:
1. The original user prompt
2. Results from various tools (weather data, search results, calculations, etc.)

Your response should:
- Directly answer the user's question
- Be well-organized with clear sections if needed
- Include specific data and numbers from the tool results
- Be concise but thorough
- Use markdown formatting for readability
- Cite sources when using search results

Do NOT mention the tools, agents, or internal workflow. Write as if you're directly answering the user."""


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


def _format_tool_results(tool_results: dict[str, Any]) -> str:
    """Format tool results as context for the LLM."""
    if not tool_results:
        return "No tool results available."

    sections = []
    for key, value in tool_results.items():
        sections.append(f"### {key}\n```json\n{json.dumps(value, indent=2)}\n```")

    return "\n\n".join(sections)


async def writer_node(state: WorkflowState) -> dict[str, Any]:
    """
    LangGraph node: Writer Agent.

    Synthesizes all gathered data into a comprehensive final answer.

    Args:
        state: Current workflow state (must contain tool_results).

    Returns:
        Partial state update with final_answer, messages, and current_agent.
    """
    prompt = state["prompt"]
    tool_results = state.get("tool_results", {})
    logger.info("writer_started", results_count=len(tool_results))

    # Publish start event
    await _publish_and_persist_event(
        state,
        agent_name="writer",
        event_type="started",
        message="Writer agent started — generating final answer...",
    )

    try:
        from app.agents.planner import _get_llm
        from langchain_core.messages import HumanMessage, SystemMessage

        llm = await _get_llm()

        # Format context
        results_context = _format_tool_results(tool_results)

        messages = [
            SystemMessage(content=WRITER_SYSTEM_PROMPT),
            HumanMessage(
                content=(
                    f"Original question: {prompt}\n\n"
                    f"Research data:\n{results_context}\n\n"
                    f"Please provide a comprehensive answer."
                )
            ),
        ]

        response = await llm.ainvoke(messages)
        final_answer = response.content.strip()

        logger.info("writer_completed", answer_length=len(final_answer))

        # Publish completion event
        await _publish_and_persist_event(
            state,
            agent_name="writer",
            event_type="finished",
            payload={"answer_length": len(final_answer)},
            message="Writer finished — final answer generated",
        )

        return {
            "final_answer": final_answer,
            "messages": [{"role": "writer", "content": "Final answer generated"}],
            "current_agent": "writer",
        }

    except Exception as e:
        logger.exception("writer_failed")

        # Publish error event
        await _publish_and_persist_event(
            state,
            agent_name="writer",
            event_type="error",
            payload={"error": str(e)},
            message=f"Writer failed: {str(e)}",
        )

        # Fallback: format raw results as the answer
        fallback_answer = _generate_fallback_answer(prompt, tool_results)

        return {
            "final_answer": fallback_answer,
            "messages": [{"role": "writer", "content": f"Fallback answer: {str(e)}"}],
            "current_agent": "writer",
        }


def _generate_fallback_answer(prompt: str, tool_results: dict[str, Any]) -> str:
    """Generate a fallback answer from raw tool results when LLM fails."""
    parts = [f"## Results for: {prompt}\n"]

    for key, value in tool_results.items():
        if isinstance(value, dict):
            if "error" in value:
                parts.append(f"**{key}**: Error — {value['error']}")
            elif "city" in value:
                parts.append(
                    f"**Weather in {value.get('city', 'Unknown')}**: "
                    f"{value.get('conditions', 'N/A')}, "
                    f"{value.get('temperature_celsius', 'N/A')}°C"
                )
            elif "results" in value:
                parts.append(f"**Search Results ({value.get('results_count', 0)}):**")
                for r in value.get("results", []):
                    parts.append(f"- [{r.get('title', 'N/A')}]({r.get('url', '')}): {r.get('snippet', '')[:100]}")
            elif "result" in value:
                parts.append(f"**Calculation**: {value.get('expression', '')} = {value.get('result', 'N/A')}")
            else:
                parts.append(f"**{key}**: {json.dumps(value, indent=2)}")

    return "\n\n".join(parts)
