"""API de busca semântica unificada e alertas."""

import asyncio
import logging

from fastapi import APIRouter, HTTPException

from src.application.alerts_service import get_proactive_alerts
from src.application.recommendations_service import get_recommendations
from src.application.search_summary_service import search_with_summary
from src.application.sync_services import sync_all_to_unified
from src.application.unified_store import UNIFIED_COLLECTION
from src.infrastructure.vector_store import get_collection, similarity_search

router = APIRouter()
logger = logging.getLogger(__name__)


def _embedding_error(exc: Exception) -> str | None:
    msg = str(exc).lower()
    if "not found" in msg and ("pull" in msg or "ollama" in msg):
        from src.config import Settings

        m = Settings().ollama_embedding_model
        return f"Modelo '{m}' não encontrado. Execute: docker exec jarvis-ollama ollama pull {m}"
    return None


def _search_unified(q: str, k: int, source: str | None) -> list:
    """Busca em jarvis_unified com fallback para jarvis_docs."""
    docs = similarity_search(
        q, k=k, collection_name=UNIFIED_COLLECTION, source_filter=source
    )
    if not docs:
        docs = similarity_search(
            q, k=k, collection_name="jarvis_docs", source_filter=source
        )
    return docs


@router.get("/unified")
def search_unified(q: str = "", k: int = 10, source: str | None = None):
    """
    Busca semântica em todas as fontes indexadas (Obsidian, GLPI, Email, SEI).
    source: obsidian | glpi | email | sei | null (todas)
    """
    if not q.strip():
        return {"results": []}
    try:
        docs = _search_unified(q, k=k, source=source)
        return {
            "results": [
                {
                    "content": d.page_content[:600],
                    "source": d.metadata.get("source", "?"),
                    "metadata": d.metadata,
                }
                for d in docs
            ]
        }
    except Exception as e:
        logger.exception("Search failed")
        detail = _embedding_error(e) or str(e)
        raise HTTPException(status_code=503, detail=detail) from e


@router.get("/unified/summary")
def search_unified_with_summary(
    q: str = "",
    k: int = 20,
    source: str | None = None,
):
    """
    Busca semântica que coleta todas as informações relacionadas e gera um resumo
    via LLM local, indicando a localização de cada dado (Obsidian, GLPI, e-mail, SEI).
    """
    if not q.strip():
        return {"query": "", "summary": "", "sources": [], "raw_count": 0}
    try:
        return asyncio.run(search_with_summary(q, k=k, source_filter=source))
    except Exception as e:
        logger.exception("Search summary failed")
        detail = _embedding_error(e) or str(e)
        raise HTTPException(status_code=503, detail=detail) from e


@router.get("/alerts")
def get_alerts():
    """Retorna alertas proativos de GLPI, Email e SEI com tag de origem."""
    try:
        return asyncio.run(get_proactive_alerts())
    except Exception as e:
        logger.exception("Alerts failed")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/recommendations")
def get_recommendations_route():
    """
    Analisa dados de todas as integrações e retorna recomendações do que realizar
    (entregas, pendências) com tags de origem (obsidian, glpi, email, sei).
    """
    try:
        return asyncio.run(get_recommendations())
    except Exception as e:
        logger.exception("Recommendations failed")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/stats")
def get_search_stats():
    """Retorna contagem de documentos por coleção (útil para debug)."""
    try:
        unified = get_collection(UNIFIED_COLLECTION).count()
        legacy = get_collection("jarvis_docs").count()
        return {
            "jarvis_unified": unified,
            "jarvis_docs": legacy,
            "total": unified + legacy,
        }
    except Exception as e:
        return {"error": str(e), "jarvis_unified": 0, "jarvis_docs": 0, "total": 0}


@router.post("/sync-all")
def trigger_sync_all():
    """Sincroniza todas as fontes para o store unificado (background)."""
    from src.tasks.unified_tasks import sync_all_sources

    t = sync_all_sources.delay()
    return {"status": "started", "task_id": t.id}


@router.post("/sync-all/now")
def trigger_sync_all_now():
    """Sincroniza todas as fontes de forma síncrona."""
    try:
        result = asyncio.run(sync_all_to_unified())
        return result
    except Exception as e:
        logger.exception("Sync all failed")
        raise HTTPException(status_code=500, detail=str(e)) from e
