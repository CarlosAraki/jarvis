"""Celery tasks para integração de e-mail."""

import asyncio

from src.celery_app import app
from src.config import Settings

settings = Settings()


@app.task
def process_inbox() -> dict:
    """Processa caixa de entrada para e-mails de trabalho e urgentes."""
    from src.integrations.email_agent import EmailAgent

    if not settings.email_imap_host:
        return {"status": "skipped", "count": 0, "reason": "EMAIL_IMAP_HOST not configured"}

    smtp_host = settings.email_smtp_host
    if not smtp_host and "imap.gmail" in settings.email_imap_host:
        smtp_host = "smtp.gmail.com"

    agent = EmailAgent(
        imap_host=settings.email_imap_host,
        imap_port=settings.email_imap_port,
        smtp_host=smtp_host or settings.email_imap_host,
        smtp_port=settings.email_smtp_port,
        user=settings.email_user or "",
        password=settings.email_password or "",
        use_tls=settings.email_use_tls,
    )

    ok, err = agent.connect_sync()
    if not ok:
        return {"status": "error", "count": 0, "message": f"IMAP: {err}"}

    async def _run():
        mails = await agent.fetch_recent_mails(limit=20)
        await agent.disconnect()
        urgent = [m for m in mails if m.get("is_urgent")]
        return {"status": "ok", "count": len(mails), "urgent": len(urgent)}

    return asyncio.run(_run())
