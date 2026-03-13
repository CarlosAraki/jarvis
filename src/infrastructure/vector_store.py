"""Vector store infrastructure - ChromaDB."""

from pathlib import Path

import chromadb
from chromadb.config import Settings as ChromaSettings

from src.config import Settings

settings = Settings()
Path(settings.chroma_persist_dir).mkdir(parents=True, exist_ok=True)

_client = chromadb.PersistentClient(
    path=settings.chroma_persist_dir,
    settings=ChromaSettings(anonymized_telemetry=False),
)


def get_collection(name: str = "jarvis_docs"):
    """Get or create a ChromaDB collection."""
    return _client.get_or_create_collection(name=name, metadata={"hnsw:space": "cosine"})
