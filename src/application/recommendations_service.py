"""Serviço de recomendações - analisa dados das integrações e sugere ações."""

import asyncio
from datetime import datetime

from src.application.alerts_service import get_proactive_alerts

# Mapeamento tipo -> ação sugerida (texto para o checklist)
ACTION_BY_TYPE = {
    "chamado_aberto": ("Atender chamado", "glpi", "trabalho", 1),
    "email_urgente": ("Responder e-mail urgente", "email", "trabalho", 1),
    "processo_pendente": ("Analisar processo SEI", "sei", "trabalho", 2),
    "nota_recente": ("Revisar nota", "obsidian", "pessoal", 3),
}


def _build_label(alert: dict) -> str:
    """Constrói o rótulo acionável da recomendação."""
    t = alert.get("type", "")
    title = alert.get("title", "")
    action_info = ACTION_BY_TYPE.get(t, ("Dar atenção", "outro", "trabalho", 2))
    action = action_info[0]
    if t == "chamado_aberto" and alert.get("id"):
        return f"{action} #{alert['id']}: {title}"
    if t == "email_urgente" and alert.get("from"):
        return f"{action}: {title} (de: {alert['from']})"
    return f"{action}: {title}"


async def get_recommendations() -> dict:
    """
    Analisa dados de todas as integrações (GLPI, SEI, Email, Obsidian)
    e retorna recomendações do que realizar, com tag de origem.
    """
    data = await get_proactive_alerts()
    recommendations = []

    for a in data.get("alerts", []):
        t = a.get("type", "")
        action_info = ACTION_BY_TYPE.get(t, ("Dar atenção", "outro", "trabalho", 2))
        action, source, categoria, priority = action_info

        recommendations.append({
            "id": f"{a.get('source', '')}_{a.get('type', '')}_{a.get('id', '')}",
            "label": _build_label(a),
            "action": action,
            "source": a.get("source", source),
            "tipo": categoria,  # pessoal | trabalho
            "priority": priority,  # 1=alta, 2=média, 3=baixa
            "raw": a,
        })

    # Ordena por prioridade (1 primeiro) e depois por source
    recommendations.sort(key=lambda x: (x["priority"], x["source"]))

    by_source = {}
    for r in recommendations:
        s = r["source"]
        by_source[s] = by_source.get(s, 0) + 1

    return {
        "recommendations": recommendations,
        "total": len(recommendations),
        "by_source": by_source,
        "generated_at": datetime.now().isoformat(),
    }
