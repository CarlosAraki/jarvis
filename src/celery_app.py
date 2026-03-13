"""Celery application for background task orchestration."""

from celery import Celery
from celery.schedules import crontab

from src.config import Settings

settings = Settings()

app = Celery(
    "jarvis",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "src.tasks.glpi_tasks",
        "src.tasks.email_tasks",
        "src.tasks.notes_tasks",
    ],
)

app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="America/Sao_Paulo",
    enable_utc=True,
)

# Scheduled tasks (Celery Beat)
app.conf.beat_schedule = {
    "check-glpi-tickets": {
        "task": "src.tasks.glpi_tasks.check_critical_tickets",
        "schedule": crontab(minute="*/15"),  # Every 15 minutes
    },
    "sync-notes-to-vector-db": {
        "task": "src.tasks.notes_tasks.sync_obsidian_notes",
        "schedule": crontab(minute="*/30"),  # Every 30 minutes
    },
}
