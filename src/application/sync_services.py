"""Serviços de sync para indexar dados de todas as fontes no store unificado."""

import asyncio
import hashlib
from datetime import date, datetime
from pathlib import Path

from langchain_core.documents import Document

from src.application.unified_store import UNIFIED_COLLECTION
from src.config import Settings
from src.infrastructure.vector_store import add_documents
from src.integrations.email_agent import EmailAgent
from src.integrations.glpi_agent import GLPIAgent
from src.integrations.notes_agent import NotesAgent
from src.integrations.sei_agent import SEIAgent

settings = Settings()


def _sanitize_metadata(metadata: dict) -> dict:
    """Converte valores para tipos compatíveis com ChromaDB."""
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


def _doc_id(prefix: str, key: str) -> str:
    return hashlib.sha256(f"{prefix}:{key}".encode()).hexdigest()[:20]


# --- OBSIDIAN ---
async def sync_obsidian_to_unified(vault_path: str | Path | None = None) -> dict:
    """Indexa notas Obsidian no store unificado com source=obsidian."""
    path = Path(vault_path) if vault_path else Path(settings.obsidian_vault_path)
    agent = NotesAgent(path)
    if not await agent.connect():
        return {"source": "obsidian", "indexed": 0, "errors": 1}
    docs, ids = [], []
    for f in await agent.list_markdown_files():
        try:
            p = agent.parse_markdown(f)
            if not p.get("content"):
                continue
            meta = _sanitize_metadata({**p["metadata"], "source": "obsidian"})
            docs.append(Document(page_content=p["content"], metadata=meta))
            ids.append(_doc_id("obsidian", p["doc_id"]))
        except Exception:
            pass
    if docs:
        add_documents(docs, collection_name=UNIFIED_COLLECTION, ids=ids)
    return {"source": "obsidian", "indexed": len(docs), "errors": 0}


# --- GLPI ---
async def sync_glpi_to_unified() -> dict:
    """Indexa chamados abertos do GLPI no store unificado com source=glpi."""
    if not settings.glpi_base_url:
        return {"source": "glpi", "indexed": 0, "errors": 0}
    agent = GLPIAgent(
        base_url=settings.glpi_base_url,
        user=settings.glpi_user,
        password=settings.glpi_password,
        app_token=settings.glpi_app_token,
        user_token=settings.glpi_user_token,
    )
    if not agent._connect_sync():
        return {"source": "glpi", "indexed": 0, "errors": 1}
    docs, ids = [], []
    try:
        tickets = await agent.get_open_tickets()
        allowed = settings.glpi_allowed_ticket_ids()
        for t in tickets[:50]:
            tid = t.get("id")
            if not tid:
                continue
            if allowed is not None and str(tid) not in allowed:
                continue
            full = agent.get_ticket(tid)
            if not full:
                continue
            name = full.get("name", "") or f"Chamado #{tid}"
            content = full.get("content", "") or ""
            text = f"{name}\n\n{content}"[:4000]
            meta = {"source": "glpi", "ticket_id": str(tid), "title": name}
            docs.append(Document(page_content=text, metadata=meta))
            ids.append(_doc_id("glpi", str(tid)))
        agent.disconnect()
    except Exception:
        try:
            agent.disconnect()
        except Exception:
            pass
    if docs:
        add_documents(docs, collection_name=UNIFIED_COLLECTION, ids=ids)
    return {"source": "glpi", "indexed": len(docs), "errors": 0}


# --- EMAIL ---
async def sync_email_to_unified() -> dict:
    """Indexa e-mails recentes no store unificado com source=email."""
    if not settings.email_imap_host:
        return {"source": "email", "indexed": 0, "errors": 0}
    smtp = settings.email_smtp_host or "smtp.gmail.com"
    agent = EmailAgent(
        imap_host=settings.email_imap_host,
        imap_port=settings.email_imap_port,
        smtp_host=smtp,
        smtp_port=settings.email_smtp_port,
        user=settings.email_user or "",
        password=settings.email_password or "",
        use_tls=settings.email_use_tls,
    )
    ok, _ = agent.connect_sync()
    if not ok:
        return {"source": "email", "indexed": 0, "errors": 1}
    mails = await agent.fetch_recent_mails(limit=30)
    await agent.disconnect()
    docs, ids = [], []
    for m in mails:
        subj = m.get("subject", "")
        body = m.get("body_preview", "")
        text = f"Assunto: {subj}\nDe: {m.get('from','')}\n\n{body}"[:4000]
        mid = m.get("id", "")
        meta = {"source": "email", "subject": subj, "is_urgent": m.get("is_urgent", False)}
        docs.append(Document(page_content=text, metadata=meta))
        ids.append(_doc_id("email", str(mid)))
    if docs:
        add_documents(docs, collection_name=UNIFIED_COLLECTION, ids=ids)
    return {"source": "email", "indexed": len(docs), "errors": 0}


# --- SEI ---
async def sync_sei_to_unified() -> dict:
    """Indexa processos SEI da caixa de entrada no store unificado com source=sei."""
    if not settings.sei_base_url:
        return {"source": "sei", "indexed": 0, "errors": 0}
    agent = SEIAgent(
        base_url=settings.sei_base_url,
        user=settings.sei_user,
        password=settings.sei_password,
        organization=settings.sei_organization,
    )
    if not await agent.connect():
        return {"source": "sei", "indexed": 0, "errors": 1}
    items = await agent.get_inbox()
    await agent.disconnect()
    docs, ids = [], []
    for i, item in enumerate(items[:30]):
        raw = item.get("raw", "")
        if not raw.strip():
            continue
        meta = {"source": "sei"}
        docs.append(Document(page_content=raw[:4000], metadata=meta))
        ids.append(_doc_id("sei", str(i)))
    if docs:
        add_documents(docs, collection_name=UNIFIED_COLLECTION, ids=ids)
    return {"source": "sei", "indexed": len(docs), "errors": 0}


async def sync_all_to_unified() -> dict:
    """Sincroniza todas as fontes para o store unificado."""
    r_obs = await sync_obsidian_to_unified()
    r_glpi = await sync_glpi_to_unified()
    r_email = await sync_email_to_unified()
    r_sei = await sync_sei_to_unified()
    return {
        "obsidian": r_obs,
        "glpi": r_glpi,
        "email": r_email,
        "sei": r_sei,
        "total_indexed": r_obs["indexed"] + r_glpi["indexed"] + r_email["indexed"] + r_sei["indexed"],
    }
