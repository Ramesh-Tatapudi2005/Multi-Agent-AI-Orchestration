"""
Abstract base repository with generic CRUD operations.

WHY THIS FILE EXISTS:
    Provides a type-safe, reusable base for all data access. Every
    repository inherits from BaseRepository[T] and gets create, get,
    update, list operations for free. Specific repositories add
    domain-specific queries.

RESPONSIBILITIES:
    - Generic CRUD operations (Create, Read, Update, Delete)
    - Type-safe through Python generics
    - Consistent error handling for database operations

DESIGN DECISIONS:
    - Generic[T] with SQLAlchemy model type parameter
    - All operations are async (asyncpg driver)
    - Session passed in constructor (injected by FastAPI DI)
    - No implicit commits — caller controls transaction boundaries
"""

from __future__ import annotations

import uuid
from typing import Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.base import Base

logger = get_logger(__name__)

# Type variable for ORM model classes
T = TypeVar("T", bound=Base)


class BaseRepository(Generic[T]):
    """
    Generic async repository providing CRUD operations for any ORM model.

    Type Parameters:
        T: SQLAlchemy ORM model class that extends Base.

    Usage:
        class TaskRepository(BaseRepository[TaskRun]):
            def __init__(self, session: AsyncSession):
                super().__init__(TaskRun, session)
    """

    def __init__(self, model_class: type[T], session: AsyncSession) -> None:
        """
        Initialize the repository.

        Args:
            model_class: The SQLAlchemy model class this repository operates on.
            session: The async database session (injected by DI).
        """
        self._model_class = model_class
        self._session = session

    async def create(self, **kwargs: object) -> T:
        """
        Create a new record.

        Args:
            **kwargs: Column values for the new record.

        Returns:
            The created model instance with generated id and timestamps.
        """
        instance = self._model_class(**kwargs)
        self._session.add(instance)
        await self._session.flush()  # Generates id without committing
        await self._session.refresh(instance)
        logger.debug(
            "repository_create",
            model=self._model_class.__name__,
            id=str(instance.id),
        )
        return instance

    async def get_by_id(self, record_id: uuid.UUID) -> T | None:
        """
        Retrieve a record by its UUID primary key.

        Args:
            record_id: The UUID of the record to retrieve.

        Returns:
            The model instance, or None if not found.
        """
        result = await self._session.get(self._model_class, record_id)
        return result

    async def update(self, record_id: uuid.UUID, **kwargs: object) -> T | None:
        """
        Update a record by its UUID primary key.

        Args:
            record_id: The UUID of the record to update.
            **kwargs: Column values to update.

        Returns:
            The updated model instance, or None if not found.
        """
        instance = await self.get_by_id(record_id)
        if instance is None:
            return None

        for key, value in kwargs.items():
            if hasattr(instance, key):
                setattr(instance, key, value)

        await self._session.flush()
        await self._session.refresh(instance)
        logger.debug(
            "repository_update",
            model=self._model_class.__name__,
            id=str(record_id),
            fields=list(kwargs.keys()),
        )
        return instance

    async def list_all(self, limit: int = 100, offset: int = 0) -> list[T]:
        """
        List records with pagination.

        Args:
            limit: Maximum number of records to return.
            offset: Number of records to skip.

        Returns:
            List of model instances.
        """
        stmt = (
            select(self._model_class)
            .order_by(self._model_class.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def delete(self, record_id: uuid.UUID) -> bool:
        """
        Delete a record by its UUID primary key.

        Args:
            record_id: The UUID of the record to delete.

        Returns:
            True if the record was deleted, False if not found.
        """
        instance = await self.get_by_id(record_id)
        if instance is None:
            return False

        await self._session.delete(instance)
        await self._session.flush()
        logger.debug(
            "repository_delete",
            model=self._model_class.__name__,
            id=str(record_id),
        )
        return True
