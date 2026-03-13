"""Health check endpoints."""

from fastapi import APIRouter

router = APIRouter()


@router.get("")
def health_check():
    """Basic health check."""
    return {"status": "healthy"}


@router.get("/ready")
def readiness_check():
    """Readiness probe - checks if services are available."""
    # TODO: Add checks for Redis, Ollama, ChromaDB
    return {"status": "ready"}
