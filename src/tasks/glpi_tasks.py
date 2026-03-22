"""Celery tasks para integração GLPI."""

import asyncio

from src.celery_app import app
from src.config import Settings
from src.integrations.glpi_agent import GLPIAgent

settings = Settings()


@app.task
def check_critical_tickets() -> dict:
    """Verifica chamados abertos no GLPI."""
    if not settings.glpi_base_url:
        return {"status": "skipped", "count": 0, "reason": "GLPI não configurado"}

    agent = GLPIAgent(
        base_url=settings.glpi_base_url,
        user=settings.glpi_user,
        password=settings.glpi_password,
        app_token=settings.glpi_app_token,
        user_token=settings.glpi_user_token,
    )

    async def _run():
        if not await agent.connect():
            return {"status": "error", "count": 0}
        tickets = await agent.get_open_tickets()
        allowed = settings.glpi_allowed_ticket_ids()
        if allowed is not None:
            tickets = [t for t in tickets if str(t.get("id", "")) in allowed]
        agent.disconnect()
        return {"status": "ok", "count": len(tickets)}

    return asyncio.run(_run())
