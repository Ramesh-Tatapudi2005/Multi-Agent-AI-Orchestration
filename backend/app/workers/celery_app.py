"""
Celery application factory.

WHY THIS FILE EXISTS:
    Creates and configures the Celery application instance used by
    workers to execute background tasks. The Celery app is the bridge
    between FastAPI (task producer) and workers (task consumers).

RESPONSIBILITIES:
    - Create Celery app with Redis broker
    - Configure task serialization and retry policies
    - Register task modules for auto-discovery
    - Set concurrency and resource limits

COMMUNICATES WITH:
    - Redis (message broker + result backend)
    - workflow_task.py (task definitions)
    - docker-compose.yml (worker process)

DESIGN DECISIONS:
    - Redis for both broker and result backend (simplicity)
    - JSON serialization (human-readable, debuggable)
    - Task auto-discovery from workers package
    - Late acks for reliability (task stays in queue until completed)
"""

from __future__ import annotations

import os

from celery import Celery

# Read broker URL from environment (set by docker-compose)
CELERY_BROKER_URL = os.environ.get(
    "CELERY_BROKER_URL",
    "redis://localhost:6379/1",
)
CELERY_RESULT_BACKEND = os.environ.get(
    "CELERY_RESULT_BACKEND",
    "redis://localhost:6379/2",
)

# Create Celery application
celery_app = Celery(
    "multi_agent_ai",
    broker=CELERY_BROKER_URL,
    backend=CELERY_RESULT_BACKEND,
)

# ---------- Configuration ----------
celery_app.conf.update(
    # Serialization
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],

    # Timezone
    timezone="UTC",
    enable_utc=True,

    # Reliability
    task_acks_late=True,  # Acknowledge task after completion (not on receipt)
    worker_prefetch_multiplier=1,  # One task at a time per worker

    # Retry policy
    task_default_retry_delay=5,  # 5 seconds between retries
    task_max_retries=3,

    # Result expiration
    result_expires=3600,  # Results expire after 1 hour

    # Task time limits
    task_soft_time_limit=300,  # Soft limit: 5 minutes
    task_time_limit=360,  # Hard limit: 6 minutes

    # Task discovery
    imports=["app.workers.workflow_task"],
)
