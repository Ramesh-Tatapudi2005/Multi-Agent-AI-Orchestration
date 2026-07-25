"""
FastAPI application factory.

WHY THIS FILE EXISTS:
    Single entry point that assembles the FastAPI application with all
    middleware, exception handlers, routers, and lifespan events. The
    factory pattern allows creating different app configurations for
    testing vs. production.

RESPONSIBILITIES:
    - Create and configure FastAPI instance
    - Register CORS middleware
    - Register exception handlers
    - Include API routers
    - Manage application lifespan (startup/shutdown)

DESIGN DECISIONS:
    - Lifespan context manager for clean startup/shutdown
    - CORS configured from environment for security
    - Health endpoint at root level (not behind /api) for Docker checks
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import get_logger, setup_logging
from app.database.engine import dispose_engine, init_engine

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager.

    Startup:
        - Initialize logging
        - Initialize database engine and create tables
    Shutdown:
        - Dispose database engine (close connection pool)
    """
    settings = get_settings()

    # ---------- Startup ----------
    setup_logging(
        log_level=settings.log_level,
        json_output=settings.app_env == "production",
    )
    logger.info(
        "application_starting",
        app_name=settings.app_name,
        environment=settings.app_env,
    )

    # Initialize database
    await init_engine(settings.effective_database_url)
    logger.info("database_initialized")

    yield

    # ---------- Shutdown ----------
    logger.info("application_shutting_down")
    await dispose_engine()
    logger.info("database_connections_closed")


def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        Fully configured FastAPI instance ready to serve requests.
    """
    settings = get_settings()

    app = FastAPI(
        title="Multi-Agent AI Orchestration API",
        description="Production-ready multi-agent system with LangGraph orchestration",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs" if settings.app_debug else None,
        redoc_url="/redoc" if settings.app_debug else None,
    )

    # ---------- CORS ----------
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.api_cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ---------- Exception Handlers ----------
    register_exception_handlers(app)

    # ---------- Health Check ----------
    @app.get("/health", tags=["Health"])
    async def health_check() -> dict[str, str]:
        """Health check endpoint for Docker and load balancers."""
        return {"status": "healthy", "service": settings.app_name}

    # ---------- Routers ----------
    # Will be added in Phase 8 when API routes are implemented
    # from app.api.router import api_router
    # app.include_router(api_router, prefix="/api")

    logger.info("fastapi_app_created", debug=settings.app_debug)
    return app


# Module-level app instance for Uvicorn
app = create_app()
