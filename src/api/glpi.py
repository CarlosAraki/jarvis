"""Endpoints da API GLPI."""

import asyncio

from fastapi import APIRouter, HTTPException

from src.config import Settings
from src.integrations.glpi_agent import GLPIAgent

router = APIRouter()
settings = Settings()


def _get_agent() -> GLPIAgent:
    """Cria agente GLPI com a config atual."""
    return GLPIAgent(
        base_url=settings.glpi_base_url,
        user=settings.glpi_user,
        password=settings.glpi_password,
        app_token=settings.glpi_app_token,
        user_token=settings.glpi_user_token,
    )


@router.get("/ticket/{ticket_id}")
def get_ticket(ticket_id: int):
    """Obtém um ticket pelo ID."""
    if not settings.glpi_base_url:
        raise HTTPException(status_code=503, detail="GLPI não configurado")
    agent = _get_agent()
    try:
        ticket = agent.get_ticket(ticket_id)
        if ticket is None:
            raise HTTPException(status_code=404, detail="Ticket não encontrado")
        return ticket
    finally:
        agent.disconnect()


@router.get("/tickets/open")
async def get_open_tickets():
    """Lista chamados abertos (status notold). Filtra por GLPI_TICKET_FILTER se configurado."""
    if not settings.glpi_base_url:
        raise HTTPException(status_code=503, detail="GLPI não configurado")
    agent = _get_agent()
    try:
        tickets = await agent.get_open_tickets()
        allowed = settings.glpi_allowed_ticket_ids()
        if allowed is not None:
            tickets = [t for t in tickets if str(t.get("id", "")) in allowed]
        return {"count": len(tickets), "tickets": tickets}
    finally:
        agent.disconnect()
