"""Notes sync use case - Obsidian vault to ChromaDB (store unificado)."""

import asyncio
import hashlib
from datetime import date, datetime
from pathlib import Path

from langchain_core.documents import Document

from src.config import Settings


def _doc_id(prefix: str, key: str) -> str:
    return hashlib.sha256(f"{prefix}:{key}".encode()).hexdigest()[:20]


def _sanitize_metadata(metadata: dict) -> dict:
    """Convert metadata values to ChromaDB-compatible types (str, int, float, bool)."""
    out = {}
    for k, v in metadata.items():
        if v is None:
            continue
        if isinstance(v, (str, int, float, bool)):
            out[k] = v
        elif isinstance(v, (date, datetime)):
            out[k] = v.isoformat()
        elif isinstance(v, list):
            out[k] = ", ".join(str(x) for x in v) if v else ""
        else:
            out[k] = str(v)
    return out
from src.application.unified_store import UNIFIED_COLLECTION
from src.infrastructure.vector_store import add_documents
from src.integrations.notes_agent import NotesAgent

settings = Settings()

NOTES_COLLECTION = UNIFIED_COLLECTION  # Store unificado


def sync_obsidian_to_vector_store(vault_path: str | Path | None = None) -> dict[str, int]:
    """Sync Obsidian vault notes to ChromaDB.

    Args:
        vault_path: Override vault path. Uses OBSIDIAN_VAULT_PATH from config if None.

    Returns:
        dict with keys: processed, indexed, errors
    """
    path = Path(vault_path) if vault_path else Path(settings.obsidian_vault_path)
    agent = NotesAgent(path)

    async def _run() -> dict[str, int]:
        if not await agent.connect():
            return {"processed": 0, "indexed": 0, "errors": 1}

        files = await agent.list_markdown_files()
        docs: list[Document] = []
        ids: list[str] = []
        errors = 0

        for filepath in files:
            try:
                parsed = agent.parse_markdown(filepath)
                if not parsed.get("content"):
                    continue
                meta = _sanitize_metadata({**parsed["metadata"], "source": "obsidian"})
                docs.append(
                    Document(page_content=parsed["content"], metadata=meta)
                )
                ids.append(_doc_id("obsidian", parsed["doc_id"]))
            except Exception:
                errors += 1

        if docs:
            add_documents(docs, collection_name=NOTES_COLLECTION, ids=ids)

        return {"processed": len(files), "indexed": len(docs), "errors": errors}

    return asyncio.run(_run())
