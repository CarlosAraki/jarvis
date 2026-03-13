"""Celery tasks for Notes (Obsidian) integration."""

from src.celery_app import app


@app.task
def sync_obsidian_notes():
    """Sync Obsidian notes to vector store."""
    # TODO: Implement via Notes_Agent
    pass
