"""
LangGraph state machine — defines the multi-agent workflow graph.

WHY THIS FILE EXISTS:
    This is the heart of the system. It wires together the Planner,
    Researcher, and Writer agents into a directed graph that LangGraph
    executes. The graph defines the flow: START → Planner → Researcher →
    Writer → END, with error handling at each step.

RESPONSIBILITIES:
    - Define the StateGraph with WorkflowState
    - Register agent nodes (planner, researcher, writer)
    - Define edges between nodes
    - Add conditional routing for error handling
    - Compile and return the runnable graph

COMMUNICATES WITH:
    - planner.py (planner_node function)
    - researcher.py (researcher_node function)
    - writer.py (writer_node function)
    - workflow_task.py (invoked by Celery task)
    - state.py (WorkflowState type)

DESIGN DECISIONS:
    - Linear flow: Planner → Researcher → Writer (simple, auditable)
    - Conditional edge after each node checks for errors
    - Error in any node routes to END (fail-fast with error in state)
    - Graph is compiled once and reused (thread-safe)
    - async invoke for non-blocking execution
"""

from __future__ import annotations

from typing import Any, Literal

from langgraph.graph import END, START, StateGraph

from app.agents.planner import planner_node
from app.agents.researcher import researcher_node
from app.agents.state import WorkflowState
from app.agents.writer import writer_node
from app.core.logging import get_logger

logger = get_logger(__name__)


def _should_continue_after_planner(state: WorkflowState) -> Literal["researcher", "__end__"]:
    """
    Conditional edge after Planner: continue to Researcher or end on error.

    If the planner produced a plan (even a fallback), continue.
    If there's an error in state, end the workflow.
    """
    if state.get("error"):
        logger.warning("workflow_ending_after_planner_error", error=state["error"])
        return END
    if not state.get("plan"):
        logger.warning("workflow_ending_no_plan")
        return END
    return "researcher"


def _should_continue_after_researcher(state: WorkflowState) -> Literal["writer", "__end__"]:
    """
    Conditional edge after Researcher: continue to Writer or end on error.

    Even if some tools failed, we proceed to the Writer (it can work
    with partial data). Only stop if there's a critical error.
    """
    if state.get("error"):
        logger.warning("workflow_ending_after_researcher_error", error=state["error"])
        return END
    return "writer"


def build_workflow_graph() -> StateGraph:
    """
    Build and compile the multi-agent workflow graph.

    Graph Structure:
        START → planner → (check error) → researcher → (check error) → writer → END

    Returns:
        Compiled LangGraph StateGraph ready for execution via .ainvoke().
    """
    logger.info("building_workflow_graph")

    # Create state graph with WorkflowState schema
    graph = StateGraph(WorkflowState)

    # ---------- Add Nodes ----------
    graph.add_node("planner", planner_node)
    graph.add_node("researcher", researcher_node)
    graph.add_node("writer", writer_node)

    # ---------- Add Edges ----------
    # START → Planner (always)
    graph.add_edge(START, "planner")

    # Planner → Researcher (conditional: check for errors)
    graph.add_conditional_edges(
        "planner",
        _should_continue_after_planner,
        {
            "researcher": "researcher",
            END: END,
        },
    )

    # Researcher → Writer (conditional: check for errors)
    graph.add_conditional_edges(
        "researcher",
        _should_continue_after_researcher,
        {
            "writer": "writer",
            END: END,
        },
    )

    # Writer → END (always)
    graph.add_edge("writer", END)

    # ---------- Compile ----------
    compiled = graph.compile()
    logger.info("workflow_graph_compiled")

    return compiled
