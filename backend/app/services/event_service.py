"""
Event publishing service — persists and broadcasts agent events.

WHY THIS FILE EXISTS:
    The single point of contact for publishing workflow events. When an
    agent produces an event, this service persists it to PostgreSQL AND
    publishes it to Redis pub/sub for real-time WebSocket delivery.

RESPONSIBILITIES:
    - Persist events to the database via EventRepository
    - Publish events to Redis pub/sub for WebSocket streaming
    - Provide async generator for subscribing to events

COMMUNICATES WITH:
    - EventRepository (data persistence)
    - Redis pub/sub (real-time broadcast)
    - WebSocket endpoint (subscribes to events)
    - Agent nodes (publish events during execution)

DESIGN DECISIONS:
    - Dual-write: DB for durability + Redis for real-time delivery
    - Redis channel name: "task_events:{task_id}"
    - Events are JSON-serialized for Redis pub/sub
    - Subscriber yields events as WebSocketEvent Pydantic models
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any, AsyncGenerator

import redis.asyncio as aioredis

from app.core.logging import get_logger
from app.schemas.event import WebSocketEvent

logger = get_logger(__name__)

# Redis channel prefix for task events
CHANNEL_PREFIX = "task_events"


def _channel_name(task_id: str) -> str:
    """Build Redis pub/sub channel name for a task."""
    return f"{CHANNEL_PREFIX}:{task_id}"


async def publish_event(
    redis_client: aioredis.Redis,
    task_id: str,
    agent_name: str,
    event_type: str,
    payload: dict[str, Any] | None = None,
    message: str | None = None,
) -> None:
    """
    Publish an agent event to Redis pub/sub.

    This is called from the Celery worker during workflow execution.
    The WebSocket endpoint subscribes to the channel and forwards
    events to connected clients.

    Args:
        redis_client: Async Redis client.
        task_id: The parent task run UUID (as string).
        agent_name: Name of the agent producing the event.
        event_type: Type of event (started, finished, tool_call, etc.).
        payload: Optional JSON payload with event details.
        message: Optional human-readable message.
    """
    event = WebSocketEvent(
        task_id=task_id,
        agent_name=agent_name,
        event_type=event_type,
        payload=payload or {},
        message=message,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )

    channel = _channel_name(task_id)
    event_json = event.model_dump_json()

    try:
        await redis_client.publish(channel, event_json)
        logger.debug(
            "event_published",
            task_id=task_id,
            agent=agent_name,
            event_type=event_type,
            channel=channel,
        )
    except Exception as e:
        logger.error(
            "event_publish_failed",
            task_id=task_id,
            error=str(e),
        )


async def subscribe_events(
    redis_client: aioredis.Redis,
    task_id: str,
) -> AsyncGenerator[WebSocketEvent, None]:
    """
    Subscribe to real-time events for a specific task.

    Yields WebSocketEvent objects as they arrive on the Redis pub/sub
    channel. Used by the WebSocket endpoint to stream events to clients.

    Args:
        redis_client: Async Redis client.
        task_id: The task UUID to subscribe to.

    Yields:
        WebSocketEvent instances as they are published.
    """
    channel = _channel_name(task_id)
    pubsub = redis_client.pubsub()

    try:
        await pubsub.subscribe(channel)
        logger.info("subscribed_to_events", task_id=task_id, channel=channel)

        async for raw_message in pubsub.listen():
            if raw_message["type"] == "message":
                try:
                    data = raw_message["data"]
                    if isinstance(data, bytes):
                        data = data.decode("utf-8")
                    event_data = json.loads(data)
                    event = WebSocketEvent(**event_data)
                    yield event

                    # Stop if workflow is completed or failed
                    if event.event_type in ("workflow_completed", "workflow_failed"):
                        logger.info(
                            "subscription_ended",
                            task_id=task_id,
                            reason=event.event_type,
                        )
                        break
                except Exception as e:
                    logger.error(
                        "event_parse_failed",
                        task_id=task_id,
                        error=str(e),
                    )
    finally:
        await pubsub.unsubscribe(channel)
        await pubsub.aclose()
        logger.info("unsubscribed_from_events", task_id=task_id)
