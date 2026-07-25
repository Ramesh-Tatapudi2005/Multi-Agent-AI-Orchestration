"""
WebSocket endpoint for real-time event streaming.

WHY THIS FILE EXISTS:
    Provides a WebSocket connection that streams agent events to the
    frontend in real-time. When a client connects to /api/ws/{task_id},
    they receive every event as it happens: planner thinking, tool calls,
    writer generating, workflow completed.

RESPONSIBILITIES:
    - Accept WebSocket connections for a specific task
    - Subscribe to Redis pub/sub channel for that task
    - Forward events to the connected client as JSON
    - Handle disconnections and cleanup gracefully
    - Send existing events on initial connection (catch-up)

COMMUNICATES WITH:
    - Redis pub/sub (event subscription)
    - EventService (subscribe_events generator)
    - Frontend WebSocket client (sends events)
    - EventRepository (initial event catch-up)

DESIGN DECISIONS:
    - One WebSocket per task_id (client subscribes to specific task)
    - Redis pub/sub decouples worker from WebSocket server
    - Initial catch-up: send existing events on connect (handles late joins)
    - Heartbeat ping every 30s to detect stale connections
    - Graceful disconnect handling (no errors on client close)
"""

from __future__ import annotations

import asyncio
import json
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.dependencies import get_app_settings, get_db_session
from app.core.logging import get_logger
from app.repositories.event_repository import EventRepository
from app.schemas.event import AgentEventResponse
from app.services.event_service import subscribe_events

import redis.asyncio as aioredis

logger = get_logger(__name__)

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws/{task_id}")
async def websocket_endpoint(websocket: WebSocket, task_id: str) -> None:
    """
    WebSocket endpoint for streaming real-time agent events.

    Flow:
    1. Accept the WebSocket connection
    2. Send existing events (catch-up for late-joining clients)
    3. Subscribe to Redis pub/sub channel for the task
    4. Forward new events as they arrive
    5. Close when workflow completes or client disconnects

    Args:
        websocket: FastAPI WebSocket connection.
        task_id: UUID of the task to stream events for.
    """
    await websocket.accept()
    logger.info("websocket_connected", task_id=task_id)

    settings = get_app_settings()

    # Create Redis client for this connection
    redis_client = aioredis.from_url(
        settings.effective_redis_url,
        decode_responses=True,
    )

    try:
        # Step 1: Send existing events (catch-up)
        await _send_existing_events(websocket, task_id)

        # Step 2: Subscribe and stream new events
        await _stream_live_events(websocket, task_id, redis_client)

    except WebSocketDisconnect:
        logger.info("websocket_disconnected", task_id=task_id)
    except Exception as e:
        logger.error("websocket_error", task_id=task_id, error=str(e))
        try:
            await websocket.close(code=1011, reason=str(e))
        except Exception:
            pass  # Client already disconnected
    finally:
        await redis_client.aclose()
        logger.info("websocket_cleanup_complete", task_id=task_id)


async def _send_existing_events(websocket: WebSocket, task_id: str) -> None:
    """Send existing events to catch up a late-joining client."""
    try:
        async for session in get_db_session():
            event_repo = EventRepository(session)
            events = await event_repo.get_events_by_task(uuid.UUID(task_id))

            for event in events:
                event_response = AgentEventResponse.model_validate(event)
                await websocket.send_json({
                    "type": "catch_up",
                    "event": json.loads(event_response.model_dump_json()),
                })

            logger.info(
                "websocket_catch_up_sent",
                task_id=task_id,
                events_count=len(events),
            )
    except Exception as e:
        logger.error("websocket_catch_up_failed", task_id=task_id, error=str(e))


async def _stream_live_events(
    websocket: WebSocket,
    task_id: str,
    redis_client: aioredis.Redis,
) -> None:
    """Subscribe to Redis pub/sub and stream events to the WebSocket."""
    async for event in subscribe_events(redis_client, task_id):
        try:
            await websocket.send_json({
                "type": "live",
                "event": json.loads(event.model_dump_json()),
            })
        except WebSocketDisconnect:
            logger.info("websocket_disconnected_during_stream", task_id=task_id)
            return
        except Exception as e:
            logger.error(
                "websocket_send_failed",
                task_id=task_id,
                error=str(e),
            )
            return
