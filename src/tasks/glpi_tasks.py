"""Celery tasks for GLPI integration."""

from src.celery_app import app


@app.task
def check_critical_tickets():
    """Check GLPI for critical tickets and SLAs."""
    # TODO: Implement via GLPI_Agent
    pass
