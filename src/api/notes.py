"""Notes / Obsidian sync endpoints."""

import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from src.application.unified_store import UNIFIED_COLLECTION
from src.infrastructure.vector_store import similarity_search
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
        detail = _embedding_model_error_detail(e) or str(e)
        raise HTTPException(status_code=503, detail=detail) from e


def _embedding_model_error_detail(exc: Exception) -> str | None:
    """Retorna mensagem amigável se for erro de modelo de embedding não encontrado."""
    msg = str(exc).lower()
    if "not found" in msg and ("pull" in msg or "ollama" in msg):
        from src.config import Settings

        model = Settings().ollama_embedding_model
        return (
            f"Modelo de embeddings '{model}' não encontrado no Ollama. "
            f"Execute: docker exec jarvis-ollama ollama pull {model}"
        )
    return None


@router.get("/search")
def search_notes(q: str = "", k: int = 5):
    """Busca semântica nas notas indexadas."""
    if not q.strip():
        return {"results": []}
    try:
        docs = similarity_search(
            q, k=k, collection_name=UNIFIED_COLLECTION, source_filter="obsidian"
        )
        return {
            "results": [
                {
                    "content": d.page_content[:500],
                    "source": d.metadata.get("source", "obsidian"),
                    "metadata": d.metadata,
                }
                for d in docs
            ]
        }
    except Exception as e:
        logger.exception("Notes search failed")
        detail = _embedding_model_error_detail(e) or str(e)
        raise HTTPException(status_code=503, detail=detail) from e
