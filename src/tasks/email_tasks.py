"""Celery tasks for Email integration."""

from src.celery_app import app


@app.task
def process_inbox():
    """Process email inbox for work-related and urgent messages."""
    # TODO: Implement via Email_Agent
    pass
