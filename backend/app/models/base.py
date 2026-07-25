"""
SQLAlchemy declarative base with common mixins.

WHY THIS FILE EXISTS:
    Provides a shared base class for all ORM models. The base includes
    common columns (id, created_at, updated_at) so every model gets them
    automatically. This eliminates boilerplate and ensures consistency.

RESPONSIBILITIES:
    - Define the declarative Base for all models
    - Provide UUID primary key mixin
    - Provide timestamp mixin

DESIGN DECISIONS:
    - UUID primary keys for globally unique identifiers (no collisions
      across distributed systems, safe for replication)
    - server_default for timestamps (set by PostgreSQL, not Python)
    - Mapped column types for SQLAlchemy 2.0 style
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """
    Declarative base for all ORM models.

    All models inherit from this class and get:
    - `id`: UUID primary key (auto-generated)
    - `created_at`: Timestamp set on insert
    - `updated_at`: Timestamp set on insert and update
    """

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
