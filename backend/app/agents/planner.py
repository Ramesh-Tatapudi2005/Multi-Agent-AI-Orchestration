"""
Planner Agent — decomposes user prompts into structured execution plans.

WHY THIS FILE EXISTS:
    The first agent in the pipeline. It receives the user's prompt and
    produces a structured plan of steps for the Researcher to execute.
    It decides which tools to use and in what order.

RESPONSIBILITIES:
    - Analyze the user's prompt
    - Break it into subtasks
    - Assign tools to each subtask
    - Return a structured plan as a list of PlanStep dicts
    - Publish planner_started / planner_finished events

COMMUNICATES WITH:
    - LLM (OpenAI or Groq via LangChain)
    - WorkflowState (reads prompt, writes plan)
    - Redis pub/sub (publishes events)
    - EventRepository (persists events)

DESIGN DECISIONS:
    - Uses structured output (JSON) from the LLM
    - System prompt instructs LLM to produce a JSON plan
    - Falls back to a simple plan if LLM fails
    - Events published at start and end for timeline UI
"""

from __future__ import annotations

import json
import uuid
from typing import Any

from app.agents.state import WorkflowState
from app.core.logging import get_logger
from app.services.event_service import publish_event

logger = get_logger(__name__)

PLANNER_SYSTEM_PROMPT = """You are a Planner Agent in a multi-agent AI system.

Your job is to analyze the user's request and create a structured execution plan.

Available tools:
- weather: Get current weather for a city (input: city name)
- web_search: Search the web for information (input: search query)
- calculator: Evaluate mathematical expressions (input: math expression)

You MUST respond with a valid JSON array of plan steps. Each step must have:
- "step_number": integer (starting from 1)
- "description": what this step accomplishes
- "agent": always "researcher" (the agent that executes tools)
- "tool": one of "weather", "web_search", "calculator", or null
- "tool_input": dict with the tool's input parameters, or null

Example response for "What's the weather in London and what is 25 * 4?":
[
    {"step_number": 1, "description": "Get weather in London", "agent": "researcher", "tool": "weather", "tool_input": {"city": "London"}},
    {"step_number": 2, "description": "Calculate 25 * 4", "agent": "researcher", "tool": "calculator", "tool_input": {"expression": "25 * 4"}}
]

If no tools are needed, create a single step with tool=null:
[
    {"step_number": 1, "description": "Answer the question directly", "agent": "researcher", "tool": null, "tool_input": null}
]

Respond ONLY with the JSON array. No markdown, no explanation, no code fences."""


async def _get_llm():
    """Get the configured LLM instance."""
    from app.core.config import get_settings

    settings = get_settings()

    if settings.llm_provider == "groq" and settings.groq_api_key:
        from langchain_groq import ChatGroq

        return ChatGroq(
            api_key=settings.groq_api_key,
            model=settings.llm_model,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
        )
    elif settings.llm_provider == "openai" and settings.openai_api_key:
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            api_key=settings.openai_api_key,
            model=settings.llm_model,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
        )
    else:
        raise ValueError(
            f"No API key configured for LLM provider '{settings.llm_provider}'. "
            "Set GROQ_API_KEY or OPENAI_API_KEY in your .env file."
        )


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


async def planner_node(state: WorkflowState) -> dict[str, Any]:
    """
    LangGraph node: Planner Agent.

    Analyzes the user's prompt and produces a structured execution plan.

    Args:
        state: Current workflow state.

    Returns:
        Partial state update with plan, messages, and current_agent.
    """
    prompt = state["prompt"]
    logger.info("planner_started", prompt=prompt[:100])

    # Publish start event
    await _publish_and_persist_event(
        state,
        agent_name="planner",
        event_type="started",
        message="Planner agent started — analyzing your request...",
    )

    try:
        llm = await _get_llm()

        # Call LLM
        from langchain_core.messages import HumanMessage, SystemMessage

        messages = [
            SystemMessage(content=PLANNER_SYSTEM_PROMPT),
            HumanMessage(content=f"Create an execution plan for: {prompt}"),
        ]

        response = await llm.ainvoke(messages)
        response_text = response.content.strip()

        # Parse JSON plan
        # Remove code fences if present
        if response_text.startswith("```"):
            response_text = response_text.split("```")[1]
            if response_text.startswith("json"):
                response_text = response_text[4:]
            response_text = response_text.strip()

        plan_data = json.loads(response_text)

        if not isinstance(plan_data, list):
            plan_data = [plan_data]

        # Validate plan steps
        plan = []
        for step in plan_data:
            plan.append({
                "step_number": step.get("step_number", len(plan) + 1),
                "description": step.get("description", "Execute step"),
                "agent": step.get("agent", "researcher"),
                "tool": step.get("tool"),
                "tool_input": step.get("tool_input"),
            })

        logger.info("planner_completed", plan_steps=len(plan))

        # Publish completion event
        await _publish_and_persist_event(
            state,
            agent_name="planner",
            event_type="finished",
            payload={"plan_steps": len(plan), "plan": plan},
            message=f"Planner finished — created {len(plan)} step(s)",
        )

        return {
            "plan": plan,
            "messages": [{"role": "planner", "content": f"Created plan with {len(plan)} steps"}],
            "current_agent": "planner",
        }

    except Exception as e:
        logger.exception("planner_failed")

        # Publish error event
        await _publish_and_persist_event(
            state,
            agent_name="planner",
            event_type="error",
            payload={"error": str(e)},
            message=f"Planner failed: {str(e)}",
        )

        # Fallback: create a simple plan with web search
        fallback_plan = [{
            "step_number": 1,
            "description": f"Search the web for: {prompt}",
            "agent": "researcher",
            "tool": "web_search",
            "tool_input": {"query": prompt},
        }]

        return {
            "plan": fallback_plan,
            "messages": [{"role": "planner", "content": f"Fallback plan created: {str(e)}"}],
            "current_agent": "planner",
        }
