"""WhatsApp Agent - Webhook integration for commands and alerts.

Receives commands via webhook, sends proactive alerts.
"""

from typing import Any

from src.integrations.base import BaseAgent


class WhatsAppAgent(BaseAgent):
    """Integrates with WhatsApp Business API / Cloud API webhooks."""

    name = "whatsapp"

    def __init__(self, webhook_verify_token: str, access_token: str) -> None:
        self.webhook_verify_token = webhook_verify_token
        self.access_token = access_token

    async def connect(self) -> bool:
        """Validate tokens are configured."""
        return bool(self.access_token and self.webhook_verify_token)

    async def disconnect(self) -> None:
        """No persistent connection."""
        pass

    async def send_message(self, to: str, text: str) -> bool:
        """Send text message via WhatsApp API."""
        # TODO: POST to https://graph.facebook.com/v18.0/{phone_id}/messages
        return False

    async def handle_incoming(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Process incoming webhook payload and return reply/action."""
        # TODO: Parse message, route to command handler, return response
        return {}
