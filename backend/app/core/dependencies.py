"""
FastAPI dependency injection providers.

WHY THIS FILE EXISTS:
    Centralizes all FastAPI Depends() providers. Routes declare their
    dependencies (db session, services, repos) via function parameters,
    and FastAPI injects them automatically.

RESPONSIBILITIES:
    - Provide async database sessions
    - Provide repository instances
    - Provide service instances
    - Provide Redis connection

DESIGN DECISIONS:
    - Generator-based dependencies for automatic cleanup (session.close())
    - Layered injection: Route → Service → Repository → Session
    - Each dependency is a thin function, easily mockable in tests
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Annotated

import redis.asyncio as aioredis
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.database.session import get_async_session


# ---------- Settings ----------
def get_app_settings() -> Settings:
    """Provide application settings."""
    return get_settings()


SettingsDep = Annotated[Settings, Depends(get_app_settings)]


# ---------- Database Session ----------
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Provide an async database session.

    Yields a session and ensures it is closed after the request,
    even if an exception occurs.
    """
    async for session in get_async_session():
        yield session


DbSessionDep = Annotated[AsyncSession, Depends(get_db_session)]


# ---------- Redis ----------
async def get_redis_client(
    settings: SettingsDep,
) -> AsyncGenerator[aioredis.Redis, None]:
    """
    Provide an async Redis client.

    Creates a connection from the pool, yields it, and ensures cleanup.
    """
    client = aioredis.from_url(
        settings.effective_redis_url,
        decode_responses=True,
    )
    try:
        yield client
    finally:
        await client.aclose()


RedisDep = Annotated[aioredis.Redis, Depends(get_redis_client)]
