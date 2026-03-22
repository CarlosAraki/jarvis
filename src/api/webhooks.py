"""Webhooks para integrações externas."""

from fastapi import APIRouter, Request
from pydantic import BaseModel

from src.config import Settings

settings = Settings()
router = APIRouter()


class SetWebhookRequest(BaseModel):
    """URL para o webhook do Telegram."""

    url: str


@router.post("/telegram/set-webhook")
async def telegram_set_webhook(body: SetWebhookRequest):
    """Define a URL do webhook do Telegram. Use: https://seu-dominio.com/webhooks/telegram"""
    if not settings.telegram_bot_token:
        return {"ok": False, "error": "TELEGRAM_BOT_TOKEN não configurado"}
    from src.integrations.telegram_agent import TelegramAgent

    agent = TelegramAgent(settings.telegram_bot_token)
    result = await agent.set_webhook(body.url)
    return result


@router.post("/telegram")
async def telegram_webhook(request: Request):
    """Webhook do Telegram Bot - recebe mensagens e comandos."""
    try:
        body = await request.json()
        from src.integrations.telegram_agent import TelegramAgent

        agent = TelegramAgent(settings.telegram_bot_token)
        parsed = agent.parse_update(body)
        if not parsed or not settings.telegram_bot_token:
            return {"ok": True}

        chat_id = parsed["chat_id"]
        text = (parsed.get("text") or "").strip().lower()

        # Comandos simples
        if text in ("/start", "/help"):
            reply = (
                "🤖 <b>Project Jarvis</b>\n\n"
                "Comandos:\n"
                "/status - Status dos recursos\n"
                "/help - Esta mensagem"
            )
        elif text == "/status":
            from src.api.status import get_all_status

            data = get_all_status()
            lines = [f"• <b>{k}</b>: {v.get('status', '?')}" for k, v in data.items()]
            reply = "📊 <b>Status</b>\n\n" + "\n".join(lines)
        else:
            reply = "Use /help para ver os comandos disponíveis."

        await agent.send_message(chat_id, reply)
    except Exception:
        pass
    return {"ok": True}
