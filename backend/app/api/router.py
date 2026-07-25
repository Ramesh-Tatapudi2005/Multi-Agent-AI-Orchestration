"""
Root API router — aggregates all route modules under /api prefix.

WHY THIS FILE EXISTS:
    Single point of inclusion for all API routes. The main app includes
    this router once, and any new route modules are added here.

RESPONSIBILITIES:
    - Include task routes
    - Include WebSocket routes
    - Set /api prefix for all routes
"""

from __future__ import annotations

from fastapi import APIRouter

from app.api.tasks import router as tasks_router
from app.api.websocket import router as websocket_router

api_router = APIRouter(prefix="/api")

# Include route modules
api_router.include_router(tasks_router)
api_router.include_router(websocket_router)
