"""FastAPI application initialization — routers, middleware, CORS, exception handlers."""
from __future__ import annotations

import asyncio
import logging
import traceback
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import settings
from app.db.base import engine
from app.core.error_logger import log_error_to_db
from app.core.logging_handler import DBLogHandler
from app.core.security import decode_access_token
from app.core.logging_context import request_path_var, user_id_var
from app.services.transport_status_monitor import run_transport_status_monitor
from app.services.account_cleanup_service import run_account_purge_monitor

logger = logging.getLogger(__name__)


# ── Middleware ─────────────────────────────────────────────────────

def register_logging_context_middleware(app: FastAPI) -> None:
    """Attach request-scoped logging context middleware before startup."""

    @app.middleware("http")
    async def attach_logging_context(request: Request, call_next):
        # populate contextvars for downstream code and log handlers
        try:
            token = None
            auth = request.headers.get("authorization")
            if auth and auth.lower().startswith("bearer "):
                token = auth.split(" ", 1)[1]
            try:
                if token:
                    payload = decode_access_token(token)
                    if payload and payload.get("sub") is not None:
                        user_id_token = int(payload.get("sub"))
                    else:
                        user_id_token = None
                else:
                    user_id_token = None
            except Exception:
                user_id_token = None
            # set contextvars
            token_path_token = request.url.path if getattr(request, "url", None) else None
            try:
                request_path_var.set(token_path_token)
                user_id_var.set(user_id_token)
            except Exception:
                pass
        except Exception:
            pass
        response = await call_next(request)
        return response


# ── Lifespan ────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan — startup & shutdown events."""
    logger.info(
        "AI configuration: provider=%s, openai_key_present=%s, gemini_key_present=%s, openai_base_url=%s",
        settings.AI_PROVIDER,
        bool(settings.OPENAI_API_KEY),
        bool(settings.GEMINI_API_KEY),
        settings.OPENAI_API_BASE_URL,
    )
    # Attach DB-backed logging handler so WARNING/ERROR logs are persisted.
    db_log_handler = None
    try:
        db_log_handler = DBLogHandler()
        db_log_handler.setLevel(logging.WARNING)
        db_log_handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
        )
        logging.getLogger().addHandler(db_log_handler)
        logger.info("DBLogHandler attached to root logger")
    except Exception:
        logger.exception("Failed to attach DBLogHandler")
    transport_monitor_task = None
    if settings.AVIATIONSTACK_API_KEY or settings.INDIAN_RAIL_API_KEY:
        transport_monitor_task = asyncio.create_task(run_transport_status_monitor())
        logger.info("Background transport status monitor started")
    else:
        logger.info("Background transport status monitor disabled; no provider keys configured")
    account_purge_task = asyncio.create_task(run_account_purge_monitor())
    yield
    # Shutdown
    if transport_monitor_task is not None:
        transport_monitor_task.cancel()
        try:
            await transport_monitor_task
        except asyncio.CancelledError:
            pass
    account_purge_task.cancel()
    try:
        await account_purge_task
    except asyncio.CancelledError:
        pass
    # Remove DB log handler so it can close cleanly
    try:
        if db_log_handler is not None:
            try:
                logging.getLogger().removeHandler(db_log_handler)
            except Exception:
                pass
            try:
                db_log_handler.close()
            except Exception:
                pass
    except Exception:
        logger.exception("Error detaching DBLogHandler")
    await engine.dispose()
    logger.info("Database engine disposed")


# ── App Factory ─────────────────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="AI-powered travel planning API with structured LLM output, PDF export, and user preferences.",
        lifespan=lifespan,
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
    )

    # CORS
    def get_cors_origins() -> list:
        if isinstance(settings.CORS_ORIGINS, list):
            return settings.CORS_ORIGINS
        if isinstance(settings.CORS_ORIGINS, str) and settings.CORS_ORIGINS:
            return [origin.strip() for origin in settings.CORS_ORIGINS.split(",")]
        return ["http://127.0.0.1:4173", "http://127.0.0.1:5173", "http://127.0.0.1:5174"]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_cors_origins(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_logging_context_middleware(app)

    # Global exception handler
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        if isinstance(exc, HTTPException):
            return JSONResponse(
                status_code=exc.status_code,
                content={"error": exc.detail},
                headers=exc.headers,
            )
        # Log locally
        logger.error(f"Unhandled exception: {exc}", exc_info=True)
        # Persist to DB for admin review (best-effort)
        try:
            metadata = None
            try:
                metadata = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
            except Exception:
                metadata = str(exc)

            # Try to extract request context if available — prefer contextvars set by middleware
            user_id = None
            request_path = None
            try:
                request_path = request_path_var.get()
            except Exception:
                request_path = getattr(request, "url", None) and request.url.path
            try:
                user_id = user_id_var.get()
            except Exception:
                # fallback to decoding token from headers
                try:
                    auth = request.headers.get("authorization")
                    if auth and auth.lower().startswith("bearer "):
                        token = auth.split(" ", 1)[1]
                        payload = decode_access_token(token)
                        if payload:
                            sub = payload.get("sub")
                            if sub is not None:
                                user_id = int(sub)
                except Exception:
                    user_id = None

            await log_error_to_db("ERROR", str(exc), metadata=metadata, user_id=user_id, request_path=request_path)
        except Exception:
            # swallow problems from logging itself
            logger.exception("Failed to persist error log")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "An unexpected error occurred",
                "code": "INTERNAL_ERROR",
            },
        )

    # Include routers
    app.include_router(api_router, prefix="/api")

    return app


app = create_app()
