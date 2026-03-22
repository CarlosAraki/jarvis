"""Serviço de alertas proativos - agrega itens de todas as fontes com tags de origem."""

import asyncio
from datetime import datetime, timedelta
from pathlib import Path

from src.config import Settings
from src.integrations.email_agent import EmailAgent
from src.integrations.glpi_agent import GLPIAgent
from src.integrations.notes_agent import NotesAgent
from src.integrations.sei_agent import SEIAgent

settings = Settings()

# Notas modificadas nas últimas 24h são consideradas alertas
OBSIDIAN_ALERT_HOURS = 24


async def get_proactive_alerts() -> dict:
    """
    Coleta alertas de Obsidian, GLPI, Email, SEI com tag de origem (source).
    """
    alerts: list[dict] = []

    # --- OBSIDIAN: notas recentemente modificadas (últimas 24h, máx 15) ---
    if getattr(settings, "obsidian_vault_path", None):
        vault = Path(settings.obsidian_vault_path)
        if vault.exists():
            agent = NotesAgent(vault)
            cutoff = datetime.now() - timedelta(hours=OBSIDIAN_ALERT_HOURS)
            recent: list[tuple[datetime, dict]] = []
            for f in await agent.list_markdown_files():
                try:
                    mtime = datetime.fromtimestamp(f.stat().st_mtime)
                    if mtime >= cutoff:
                        p = agent.parse_markdown(f)
                        title = (p.get("metadata") or {}).get("title") or f.stem
                        recent.append((mtime, {
                            "source": "obsidian",
                            "type": "nota_recente",
                            "id": p.get("doc_id", ""),
                            "title": title,
                            "file_path": p.get("metadata", {}).get("file_path", str(f)),
                            "modified": mtime.isoformat(),
                        }))
                except Exception:
                    pass
            recent.sort(key=lambda x: x[0], reverse=True)
            alerts.extend(a for _, a in recent[:15])

    # --- GLPI: chamados abertos ---
    if settings.glpi_base_url:
        agent = GLPIAgent(
            base_url=settings.glpi_base_url,
            user=settings.glpi_user,
            password=settings.glpi_password,
            app_token=settings.glpi_app_token,
            user_token=settings.glpi_user_token,
        )
        if agent._connect_sync():
            try:
                tickets = await agent.get_open_tickets()
                allowed = settings.glpi_allowed_ticket_ids()
                for t in tickets[:20]:
                    tid = t.get("id")
                    if allowed is not None and str(tid) not in allowed:
                        continue
                    full = agent.get_ticket(tid) if tid else None
                    name = (full or {}).get("name", f"Chamado #{tid}")
                    alerts.append({
                        "source": "glpi",
                        "type": "chamado_aberto",
                        "id": str(tid),
                        "title": name,
                        "created": datetime.now().isoformat(),
                    })
            finally:
                agent.disconnect()

    # --- EMAIL: urgentes ---
    if settings.email_imap_host:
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
        if agent.connect_sync()[0]:
            mails = await agent.fetch_recent_mails(limit=30)
            await agent.disconnect()
            for m in mails:
                if m.get("is_urgent"):
                    alerts.append({
                        "source": "email",
                        "type": "email_urgente",
                        "id": str(m.get("id", "")),
                        "title": m.get("subject", "(sem assunto)"),
                        "from": m.get("from", ""),
                        "created": datetime.now().isoformat(),
                    })

    # --- SEI: processos na caixa ---
    if settings.sei_base_url:
        agent = SEIAgent(
            base_url=settings.sei_base_url,
            user=settings.sei_user,
            password=settings.sei_password,
            organization=settings.sei_organization,
        )
        if await agent.connect():
            items = await agent.get_inbox()
            await agent.disconnect()
            for i, item in enumerate(items[:15]):
                raw = (item.get("raw") or "").strip()
                if raw:
                    alerts.append({
                        "source": "sei",
                        "type": "processo_pendente",
                        "id": str(i),
                        "title": raw[:200] + ("..." if len(raw) > 200 else ""),
                        "created": datetime.now().isoformat(),
                    })

    by_source = {}
    for a in alerts:
        src = a["source"]
        by_source[src] = by_source.get(src, 0) + 1

    return {
        "alerts": alerts,
        "total": len(alerts),
        "by_source": by_source,
    }
