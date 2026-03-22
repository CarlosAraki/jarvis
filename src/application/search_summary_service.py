"""Serviço de busca semântica com resumo via LLM local."""

from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, SystemMessage

from src.application.unified_store import UNIFIED_COLLECTION
from src.infrastructure.llm import get_llm
from src.infrastructure.vector_store import similarity_search


def _search_all_collections(
    query: str,
    k: int,
    source_filter: str | None,
) -> list[Document]:
    """Busca em jarvis_unified e, se vazio, faz fallback para jarvis_docs."""
    docs = similarity_search(
        query, k=k, collection_name=UNIFIED_COLLECTION, source_filter=source_filter
    )
    if docs:
        return docs
    # Fallback: coleção legada (notes antigas podem estar em jarvis_docs)
    return similarity_search(
        query, k=k, collection_name="jarvis_docs", source_filter=source_filter
    )


def _location_from_metadata(meta: dict, source: str) -> str:
    """Constrói a localização legível do dado a partir dos metadados."""
    if source == "obsidian":
        fp = meta.get("file_path") or meta.get("title") or "?"
        return f"Obsidian › {fp}"
    if source == "glpi":
        tid = meta.get("ticket_id") or "?"
        return f"GLPI › Chamado #{tid}"
    if source == "email":
        subj = meta.get("subject") or "?"
        return f"E-mail › {subj[:60]}{'...' if len(subj or '') > 60 else ''}"
    if source == "sei":
        return "SEI › Caixa de processos"
    return f"{source} › (sem detalhe)"


async def search_with_summary(
    query: str,
    k: int = 20,
    source_filter: str | None = None,
) -> dict:
    """
    Busca semântica que coleta todas as informações relacionadas e gera
    um resumo via LLM local, com indicação de onde cada dado está.
    """
    docs = _search_all_collections(query, k=k, source_filter=source_filter)
    if not docs:
        return {
            "query": query,
            "summary": (
                "Nenhum dado encontrado relacionado à busca.\n\n"
                "Execute o sync para indexar: POST /search/sync-all/now ou "
                "sync das notas em /notes/sync/now"
            ),
            "sources": [],
            "raw_count": 0,
        }

    # Monta contexto e lista de fontes com localização
    blocks = []
    sources = []

    for i, d in enumerate(docs, 1):
        meta = d.metadata or {}
        src = meta.get("source", "?")
        loc = _location_from_metadata(meta, src)
        content = (d.page_content or "").strip()[:800]
        blocks.append(f"[Fonte {i} - {loc}]\n{content}\n")
        sources.append({
            "index": i,
            "source": src,
            "location": loc,
            "content_preview": content[:200] + ("..." if len(content) > 200 else ""),
            "metadata": {k: v for k, v in meta.items() if v is not None},
        })

    context = "\n".join(blocks)

    system = (
        "Você é um assistente de TI que resume informações de múltiplas fontes. "
        "Sua tarefa: criar um resumo objetivo e útil a partir dos dados fornecidos. "
        "Para cada informação relevante, indique claramente a localização (ex: 'Conforme GLPI › Chamado #123...' ou 'No Obsidian › pasta/nota.md...'). "
        "Use o formato [Fonte N - Localização] para citar. Seja conciso e acionável."
    )
    prompt = (
        f"Busca do usuário: «{query}»\n\n"
        f"Dados encontrados:\n{context}\n\n"
        "Faça um resumo com as informações mais relevantes para a busca, "
        "sempre indicando de onde cada informação veio (localização/fonte)."
    )

    try:
        llm = get_llm()
        response = await llm.ainvoke([
            SystemMessage(content=system),
            HumanMessage(content=prompt),
        ])
        summary = response.content
    except Exception as e:
        summary = f"(Erro ao gerar resumo com LLM: {e})"

    return {
        "query": query,
        "summary": summary,
        "sources": sources,
        "raw_count": len(docs),
    }
