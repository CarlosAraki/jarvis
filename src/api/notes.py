"""Notes / Obsidian sync endpoints."""

import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from src.tasks.notes_tasks import sync_obsidian_notes

router = APIRouter()
logger = logging.getLogger(__name__)


class SyncRequest(BaseModel):
    """Optional vault path override."""

    vault_path: str | None = None


@router.post("/sync")
def trigger_notes_sync(body: SyncRequest = SyncRequest()):
    """Trigger Obsidian notes sync to vector store (runs in background)."""
    vault_path = body.vault_path
    task = sync_obsidian_notes.delay(vault_path=vault_path)
    return {"status": "started", "task_id": task.id}


@router.post("/sync/now")
def trigger_notes_sync_now(body: SyncRequest = SyncRequest()):
    """Trigger Obsidian notes sync and wait for result."""
    from src.application.notes_sync_service import sync_obsidian_to_vector_store

    try:
        vault_path = body.vault_path
        result = sync_obsidian_to_vector_store(vault_path=vault_path)
        return result
    except Exception as e:
        logger.exception("Notes sync failed")
        raise HTTPException(status_code=500, detail=str(e)) from e
