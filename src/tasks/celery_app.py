from __future__ import annotations

from celery import Celery

from src.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "ic_workflow",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    timezone="UTC",
    enable_utc=True,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_default_queue="ic_workflow",
    beat_schedule={
        "sla-monitor-hourly": {
            "task": "src.tasks.jobs.monitor_sla_task",
            "schedule": 3600.0,
        },
        "portfolio-risk-monitor-hourly": {
            "task": "src.tasks.jobs.monitor_portfolio_risk_task",
            "schedule": 3600.0,
        },
    },
    imports=("src.tasks.jobs",),
)

celery_app.autodiscover_tasks(["src.tasks"])
