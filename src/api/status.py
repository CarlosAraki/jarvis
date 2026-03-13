"""Status endpoints for monitoring all resources."""

from typing import Any

from fastapi import APIRouter

from src.config import Settings

router = APIRouter()
settings = Settings()


def _check_redis() -> dict[str, Any]:
    """Check Redis connectivity."""
    try:
        import redis

        r = redis.from_url(settings.redis_url)
        r.ping()
        return {"status": "up", "message": "Connected"}
    except Exception as e:
        return {"status": "down", "message": str(e)}


def _check_ollama() -> dict[str, Any]:
    """Check Ollama (LLM) availability."""
    try:
        import httpx

        with httpx.Client(timeout=5.0) as client:
            r = client.get(f"{settings.ollama_base_url}/api/version")
            r.raise_for_status()
            data = r.json()
        return {"status": "up", "message": "Connected", "version": data.get("version", "?")}
    except Exception as e:
        return {"status": "down", "message": str(e)}


def _check_chromadb() -> dict[str, Any]:
    """Check ChromaDB availability."""
    try:
        from src.infrastructure.vector_store import _client

        collections = _client.list_collections()
        return {
            "status": "up",
            "message": "Connected",
            "collections": len(collections),
        }
    except Exception as e:
        return {"status": "down", "message": str(e)}


@router.get("")
def get_all_status() -> dict[str, Any]:
    """Return status of all Jarvis resources."""
    return {
        "api": {"status": "up", "message": "Operational"},
        "redis": _check_redis(),
        "ollama": _check_ollama(),
        "chromadb": _check_chromadb(),
    }
