"""ResumeDxAI FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.routes import (
    ai_chat,
    auth,
    billing,
    exports,
    job_matching,
    resumes,
    templates,
    uploads,
)
from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging
from app.database.connection import dispose_engine, get_engine, get_session_factory
from app.services.template_catalog import seed_templates

settings = get_settings()
setup_logging("DEBUG" if settings.debug else "INFO")
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info(
        "Starting ResumeDxAI backend",
        extra={"extra_data": {"environment": settings.environment, "ai_provider": settings.ai_provider}},
    )
    if settings.environment == "production" and settings.storage_provider == "memory_dev":
        logger.warning(
            "STORAGE_PROVIDER is memory_dev in production; uploaded files will not persist across restarts until s3 or r2 is configured."
        )
    try:
        async with get_session_factory()() as db:
            await seed_templates(db)
    except Exception as exc:
        logger.warning("Template seed deferred or skipped on startup", extra={"extra_data": {"error": str(exc)}})
    yield
    await dispose_engine()
    logger.info("Shutdown complete")


app = FastAPI(
    title="ResumeDxAI API",
    version="1.0.0",
    description="AI-first conversational resume builder backend",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Razorpay-Signature", "X-Razorpay-Event-Id"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(_: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"detail": "Validation error", "errors": exc.errors()},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled server exception", extra={"extra_data": {"error": str(exc)}})
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected server error occurred. Please try again."},
    )


@app.get("/", tags=["Health"])
async def root_status() -> dict[str, str]:
    return {"status": "ok", "service": "resumedxai-api", "docs": "/docs", "health": "/health"}


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "resumedxai-api"}


@app.get("/ready", tags=["Health"])
async def readiness_check() -> JSONResponse:
    try:
        async with get_engine().connect() as conn:
            await conn.execute(text("SELECT 1"))
        return JSONResponse(status_code=200, content={"status": "ready", "database": "connected"})
    except Exception as exc:
        logger.error("Readiness database probe failed", extra={"extra_data": {"error": str(exc)}})
        return JSONResponse(status_code=503, content={"status": "degraded", "database": "disconnected"})


api_prefix = settings.api_prefix
app.include_router(auth.router, prefix=api_prefix)
app.include_router(templates.router, prefix=api_prefix)
app.include_router(resumes.router, prefix=api_prefix)
app.include_router(ai_chat.router, prefix=api_prefix)
app.include_router(uploads.router, prefix=api_prefix)
app.include_router(exports.router, prefix=api_prefix)
app.include_router(job_matching.router, prefix=api_prefix)
app.include_router(billing.router, prefix=api_prefix)
