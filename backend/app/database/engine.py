"""
Async SQLAlchemy engine management.

WHY THIS FILE EXISTS:
    Manages the lifecycle of the async database engine (connection pool).
    The engine is created once at startup and disposed at shutdown.

RESPONSIBILITIES:
    - Create async engine with connection pooling
    - Provide engine access to session factory
    - Create tables from ORM models (development convenience)
    - Dispose engine on shutdown

DESIGN DECISIONS:
    - Module-level _engine variable for singleton pattern
    - asyncpg driver for maximum async PostgreSQL performance
    - Connection pool: min 5, max 20 connections (tunable for production)
    - pool_pre_ping=True to detect stale connections
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.core.logging import get_logger

logger = get_logger(__name__)

# Module-level singleton
_engine: AsyncEngine | None = None


async def init_engine(database_url: str) -> AsyncEngine:
    """
    Initialize the async SQLAlchemy engine.

    Args:
        database_url: PostgreSQL connection string (asyncpg driver).

    Returns:
        The initialized AsyncEngine instance.
    """
    global _engine

    if _engine is not None:
        logger.warning("engine_already_initialized")
        return _engine

    _engine = create_async_engine(
        database_url,
        echo=False,  # Set True to log SQL queries (noisy)
        pool_size=5,
        max_overflow=15,
        pool_pre_ping=True,  # Verify connections before use
        pool_recycle=300,  # Recycle connections every 5 minutes
    )

    # Create tables (development convenience — use Alembic in production)
    from app.models.base import Base

    async with _engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    logger.info("async_engine_created", pool_size=5, max_overflow=15)
    return _engine


def get_engine() -> AsyncEngine:
    """
    Get the current engine instance.

    Raises:
        RuntimeError: If engine has not been initialized.
    """
    if _engine is None:
        raise RuntimeError(
            "Database engine not initialized. Call init_engine() first."
        )
    return _engine


async def dispose_engine() -> None:
    """Dispose the engine and close all connections in the pool."""
    global _engine
    if _engine is not None:
        await _engine.dispose()
        _engine = None
        logger.info("async_engine_disposed")
