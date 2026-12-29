"""Background job runner supporting both Celery+Redis and FastAPI BackgroundTasks."""

import asyncio

from celery import Celery
from fastapi import BackgroundTasks

from app.agent.pipeline import run_lead_pipeline
from app.config import get_settings
from app.database import SessionLocal
from app.logging_config import configure_logging, get_logger

settings = get_settings()
configure_logging(debug=settings.debug)
logger = get_logger(__name__)

celery_app = Celery(
    "leadgen_worker",
    broker=settings.redis_url,
    backend=settings.redis_url,
)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
)


def _execute_pipeline_sync(job_id: int, enrich: bool = True) -> None:
    """Create a fresh DB session and run the async pipeline inside a worker thread."""
    db = SessionLocal()
    try:
        asyncio.run(run_lead_pipeline(db=db, job_id=job_id, enrich=enrich))
    finally:
        db.close()


@celery_app.task(name="app.worker.run_search_job_task")
def run_search_job_task(job_id: int, enrich: bool = True) -> None:
    """Celery task executing the AI lead generation pipeline."""
    logger.info("celery_task_started", job_id=job_id)
    _execute_pipeline_sync(job_id=job_id, enrich=enrich)


def dispatch_search_job(
    background_tasks: BackgroundTasks, job_id: int, enrich: bool = True
) -> None:
    """Dispatch a search job to Celery or FastAPI BackgroundTasks based on config."""
    runner = get_settings().task_runner.lower().strip()
    if runner == "celery":
        try:
            run_search_job_task.delay(job_id=job_id, enrich=enrich)
            logger.info("dispatched_to_celery", job_id=job_id)
            return
        except Exception as exc:
            logger.warning(
                "celery_dispatch_failed_falling_back_to_background_tasks",
                job_id=job_id,
                error=str(exc),
            )

    background_tasks.add_task(_execute_pipeline_sync, job_id, enrich)
    logger.info("dispatched_to_fastapi_background_tasks", job_id=job_id)
