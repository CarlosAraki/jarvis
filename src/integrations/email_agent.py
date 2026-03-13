"""Email Agent - IMAP/SMTP or API integration.

Monitors inbox, filters work emails, identifies urgencies.
"""

import email
from typing import Any

from src.integrations.base import BaseAgent


class EmailAgent(BaseAgent):
    """Monitors email via IMAP, filters and categorizes messages."""

    name = "email"

    def __init__(
        self,
        imap_host: str,
        imap_port: int,
        user: str,
        password: str,
    ) -> None:
        self.imap_host = imap_host
        self.imap_port = imap_port
        self.user = user
        self.password = password

    async def connect(self) -> bool:
        """Connect to IMAP server."""
        # TODO: imaplib.IMAP4_SSL(host, port) -> login
        return True

    async def disconnect(self) -> None:
        """Close IMAP connection."""
        pass

    async def fetch_recent_mails(self, limit: int = 50) -> list[dict[str, Any]]:
        """Fetch recent emails from inbox."""
        # TODO: IMAP SEARCH ALL, FETCH
        return []

    def is_urgent(self, msg: email.message.Message) -> bool:
        """Heuristic to detect urgent emails (e.g. URGENT subject, high priority)."""
        # TODO: Check Subject, X-Priority, etc.
        return False
