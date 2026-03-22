"""Telegram Agent - Bot para comandos e alertas.

Recebe mensagens via webhook, envia alertas proativos.
"""

from typing import Any

import httpx

from src.integrations.base import BaseAgent


class TelegramAgent(BaseAgent):
    """Integra com a Telegram Bot API."""

    name = "telegram"
    API_BASE = "https://api.telegram.org/bot{token}"

    def __init__(self, bot_token: str) -> None:
        self.bot_token = bot_token
        self._base = self.API_BASE.format(token=bot_token)

    async def connect(self) -> bool:
        """Valida o token via getMe."""
        if not self.bot_token:
            return False
        try:
            async with httpx.AsyncClient() as client:
                r = await client.get(f"{self._base}/getMe", timeout=5.0)
                data = r.json()
                return data.get("ok", False)
        except Exception:
            return False

    async def disconnect(self) -> None:
        """Sem conexão persistente."""
        pass

    async def send_message(
        self,
        chat_id: int | str,
        text: str,
        parse_mode: str | None = "HTML",
        disable_web_page_preview: bool = True,
    ) -> bool:
        """Envia mensagem de texto."""
        if not self.bot_token:
            return False
        try:
            async with httpx.AsyncClient() as client:
                r = await client.post(
                    f"{self._base}/sendMessage",
                    json={
                        "chat_id": chat_id,
                        "text": text,
                        "parse_mode": parse_mode,
                        "disable_web_page_preview": disable_web_page_preview,
                    },
                    timeout=10.0,
                )
                return r.json().get("ok", False)
        except Exception:
            return False

    async def set_webhook(self, url: str) -> dict[str, Any]:
        """Define a URL do webhook para receber updates."""
        try:
            async with httpx.AsyncClient() as client:
                r = await client.post(
                    f"{self._base}/setWebhook",
                    json={"url": url},
                    timeout=10.0,
                )
                return r.json()
        except Exception as e:
            return {"ok": False, "description": str(e)}

    def parse_update(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        """Extrai chat_id e texto de um update do Telegram."""
        msg = payload.get("message") or payload.get("edited_message")
        if not msg:
            return None
        chat_id = msg.get("chat", {}).get("id")
        text = msg.get("text", "")
        return {"chat_id": chat_id, "text": text, "update_id": payload.get("update_id")}
