"""FastAPI application entry point with CORS, rate limiting, and global error handlers."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from app.ai.groq_client import GroqRateLimitError
from app.api import auth, imports, leads, searches
from app.api import settings as settings_api
from app.api.deps import limiter
from app.config import get_settings
from app.database import Base, engine
from app.logging_config import configure_logging, get_logger

settings = get_settings()
configure_logging(debug=settings.debug)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Ensure SQLite dev tables exist on startup when running without Alembic."""
    if settings.database_url.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)
        with engine.begin() as connection:
            user_columns = {
                row[1] for row in connection.exec_driver_sql("PRAGMA table_info(users)")
            }
            if "neon_auth_user_id" not in user_columns:
                connection.exec_driver_sql(
                    "ALTER TABLE users ADD COLUMN neon_auth_user_id VARCHAR(255)"
                )
            connection.exec_driver_sql(
                "CREATE UNIQUE INDEX IF NOT EXISTS "
                "ix_users_neon_auth_user_id ON users (neon_auth_user_id)"
            )
            existing_columns = {
                row[1] for row in connection.exec_driver_sql("PRAGMA table_info(leads)")
            }
            for column_name, column_type in (
                ("fit_analysis", "TEXT"),
                ("conversation_angle", "TEXT"),
                ("timing_signal", "TEXT"),
                ("evidence", "JSON"),
            ):
                if column_name not in existing_columns:
                    connection.exec_driver_sql(
                        f"ALTER TABLE leads ADD COLUMN {column_name} {column_type}"
                    )
            search_job_columns = {
                row[1]
                for row in connection.exec_driver_sql(
                    "PRAGMA table_info(search_jobs)"
                )
            }
            if "offer_context" not in search_job_columns:
                connection.exec_driver_sql(
                    "ALTER TABLE search_jobs ADD COLUMN offer_context TEXT"
                )
    logger.info(
        "app_started",
        env=settings.app_env,
        llm_provider=settings.llm_provider,
        task_runner=settings.task_runner,
    )
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="AI-powered lead search, scoring, and outreach API.",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.state.limiter = limiter

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    """Handle rate-limit exceeded errors cleanly."""
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={"detail": "Rate limit exceeded. Please slow down and try again."},
    )


@app.exception_handler(GroqRateLimitError)
async def groq_rate_limit_handler(
    request: Request, exc: GroqRateLimitError
) -> JSONResponse:
    """Return actionable retry guidance without leaking upstream quota details."""
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={"detail": str(exc)},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Return structured validation errors."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "Validation error", "errors": exc.errors()},
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch unhandled exceptions and emit structured logs without leaking stack traces."""
    logger.exception("unhandled_api_error", path=request.url.path, error=str(exc))
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal error occurred."},
    )


@app.get("/health", tags=["System"])
def health_check() -> dict:
    """Lightweight liveness probe."""
    return {
        "status": "ok",
        "llm_provider": settings.llm_provider,
        "default_lead_provider": settings.default_lead_provider,
    }


app.include_router(auth.router)
app.include_router(searches.router)
app.include_router(leads.router)
app.include_router(imports.router)
app.include_router(settings_api.router)
