"""
Pydantic v2 schemas for AgentEvent API responses and WebSocket messages.

WHY THIS FILE EXISTS:
    Defines the shape of event data returned by the API and pushed
    through WebSockets. Events are the backbone of the real-time
    timeline UI and the audit trail.

RESPONSIBILITIES:
    - Serialize AgentEvent ORM models to API responses
    - Define WebSocket message format for real-time streaming
    - Ensure consistent event structure across API and WebSocket

DESIGN DECISIONS:
    - WebSocket events include task_id for routing
    - Payload is dict[str, Any] for maximum flexibility
    - Separate schema for WebSocket vs REST (WS includes task_id)
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class AgentEventResponse(BaseModel):
    """Response schema for a single agent event (REST API)."""

    id: uuid.UUID = Field(..., description="Event UUID")
    agent_name: str = Field(..., description="Agent that generated this event")
    event_type: str = Field(..., description="Event type identifier")
    payload: dict[str, Any] = Field(
        default_factory=dict,
        description="Event payload data",
    )
    message: str | None = Field(
        None,
        description="Human-readable event message",
    )
    created_at: datetime = Field(..., description="Event timestamp")

    model_config = {"from_attributes": True}


class WebSocketEvent(BaseModel):
    """
    Event message sent through WebSocket to the frontend.

    This is the real-time counterpart of AgentEventResponse.
    It includes task_id for client-side routing.
    """

    task_id: str = Field(..., description="Parent task run ID")
    agent_name: str = Field(..., description="Agent that generated this event")
    event_type: str = Field(..., description="Event type identifier")
    payload: dict[str, Any] = Field(
        default_factory=dict,
        description="Event payload data",
    )
    message: str | None = Field(
        None,
        description="Human-readable event message",
    )
    timestamp: str = Field(..., description="ISO 8601 timestamp")
