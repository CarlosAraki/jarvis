"""Vector store infrastructure - ChromaDB with Ollama embeddings."""

from pathlib import Path
from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_ollama import OllamaEmbeddings

from src.config import Settings

settings = Settings()
Path(settings.chroma_persist_dir).mkdir(parents=True, exist_ok=True)

_client = chromadb.PersistentClient(
    path=settings.chroma_persist_dir,
    settings=ChromaSettings(anonymized_telemetry=False),
)


def get_collection(name: str = "jarvis_docs"):
    """Get or create a ChromaDB collection (raw access)."""
    return _client.get_or_create_collection(name=name, metadata={"hnsw:space": "cosine"})


def get_embeddings() -> OllamaEmbeddings:
    """Create Ollama embeddings instance."""
    return OllamaEmbeddings(
        base_url=settings.ollama_base_url,
        model=settings.ollama_embedding_model,
    )


def get_vector_store(collection_name: str = "jarvis_docs") -> Chroma:
    """Get LangChain Chroma vector store with Ollama embeddings."""
    return Chroma(
        client=_client,
        collection_name=collection_name,
        embedding_function=get_embeddings(),
    )


def add_documents(
    docs: list[Document],
    collection_name: str = "jarvis_docs",
    ids: list[str] | None = None,
) -> list[str]:
    """Add documents to the vector store. Pass ids for upsert behavior. Returns inserted IDs."""
    vs = get_vector_store(collection_name)
    return vs.add_documents(docs, ids=ids)


def similarity_search(query: str, k: int = 5, collection_name: str = "jarvis_docs") -> list[Document]:
    """Search for similar documents."""
    vs = get_vector_store(collection_name)
    return vs.similarity_search(query, k=k)
