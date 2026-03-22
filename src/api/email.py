"""Endpoints de teste para integração de e-mail."""

import asyncio

from fastapi import APIRouter

from src.config import Settings
from src.tasks.email_tasks import process_inbox

router = APIRouter()
settings = Settings()


def _run_inbox_check():
    """Executa a checagem de inbox diretamente (para testes síncronos)."""
    from src.integrations.email_agent import EmailAgent

    if not settings.email_imap_host:
        return {"status": "skipped", "count": 0, "reason": "EMAIL_IMAP_HOST não configurado"}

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


@router.post("/test-inbox")
def test_inbox():
    """Dispara process_inbox em background (Celery) e retorna task_id."""
    result = process_inbox.delay()
    return {"status": "started", "task_id": result.id}


@router.post("/test-inbox/now")
def test_inbox_now():
    """Executa checagem de inbox de forma síncrona (não precisa do Celery worker)."""
    return _run_inbox_check()


@router.get("/debug-config")
def email_debug_config():
    """Mostra config de e-mail (sanitizado) para debug."""
    u = settings.email_user or ""
    p = settings.email_password or ""
    return {
        "email_imap_host": settings.email_imap_host or "(vazio)",
        "email_imap_port": settings.email_imap_port,
        "email_user": f"{u[:3]}***{u[-4:]}" if len(u) > 7 else "(vazio ou curto)",
        "password_set": bool(p),
        "password_len": len(p),
        "password_has_spaces": " " in p,
        "password_has_newline": "\n" in p or "\r" in p,
    }
