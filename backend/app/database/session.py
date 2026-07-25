"""
Async database session factory and context manager.

WHY THIS FILE EXISTS:
    Provides async database sessions to the application. Sessions are the
    unit of work for database operations — each request gets its own session
    that is committed or rolled back at the end.

RESPONSIBILITIES:
    - Create async session factory bound to the engine
    - Provide async generator for FastAPI dependency injection
    - Ensure sessions are properly closed after use

DESIGN DECISIONS:
    - async_sessionmaker for type-safe session creation
    - expire_on_commit=False to avoid lazy-loading issues in async context
    - Generator pattern allows FastAPI to manage session lifecycle
"""

from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.database.engine import get_engine


def create_session_factory() -> async_sessionmaker[AsyncSession]:
    """
    Create an async session factory bound to the current engine.

    Returns:
        An async_sessionmaker that produces AsyncSession instances.
    """
    engine = get_engine()
    return async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,  # Don't expire objects after commit (avoids lazy load in async)
        autocommit=False,
        autoflush=False,
    )


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Async generator that yields a database session.

    Used as a FastAPI dependency. The session is automatically
    closed when the request completes (even on error).

    Yields:
        An AsyncSession instance.
    """
    session_factory = create_session_factory()
    async with session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
