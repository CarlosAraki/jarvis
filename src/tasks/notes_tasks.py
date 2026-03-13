"""Celery tasks for Notes (Obsidian) integration."""

from src.application.notes_sync_service import sync_obsidian_to_vector_store
from src.celery_app import app


@app.task
def sync_obsidian_notes(vault_path: str | None = None) -> dict[str, int]:
    """Sync Obsidian notes to vector store.

    Args:
        vault_path: Optional override for vault path (uses config if None).

    Returns:
        dict with processed, indexed, errors counts.
    """
    return sync_obsidian_to_vector_store(vault_path=vault_path)
