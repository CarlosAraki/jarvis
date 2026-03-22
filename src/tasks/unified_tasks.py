"""Celery tasks para sync e alertas unificados."""

import asyncio

from src.celery_app import app
from src.application.alerts_service import get_proactive_alerts
from src.application.sync_services import sync_all_to_unified


@app.task
def sync_all_sources() -> dict:
    """Sincroniza todas as fontes (Obsidian, GLPI, Email, SEI) para o store unificado."""
    return asyncio.run(sync_all_to_unified())


@app.task
def collect_proactive_alerts() -> dict:
    """Coleta alertas proativos de todas as fontes."""
    return asyncio.run(get_proactive_alerts())
