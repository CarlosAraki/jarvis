"""GLPI Agent - Integração via GLPI REST API.

Utiliza Basic Auth para initSession e Session-Token para requisições posteriores.
Lê chamados abertos, SLAs críticos e atualiza status.
"""

import base64
from typing import Any

import httpx

from src.integrations.base import BaseAgent


class GLPIAgent(BaseAgent):
    """Integra com a API REST do GLPI para gestão de chamados."""

    name = "glpi"

    def __init__(
        self,
        base_url: str,
        user: str = "",
        password: str = "",
        app_token: str = "",
        user_token: str = "",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.user = user
        self.password = password
        self.app_token = app_token
        self.user_token = user_token
        self._session_token: str | None = None
        self._client: httpx.Client | None = None

    def _use_basic_auth(self) -> bool:
        return bool(self.user and self.password)

    def _get_init_headers(self) -> dict[str, str]:
        """Headers para initSession."""
        headers = {"Content-Type": "application/json"}
        if self._use_basic_auth():
            creds = base64.b64encode(f"{self.user}:{self.password}".encode()).decode()
            headers["Authorization"] = f"Basic {creds}"
        else:
            headers["Authorization"] = f"user_token {self.user_token}"
            if self.app_token:
                headers["App-Token"] = self.app_token
        return headers

    def _get_session_headers(self) -> dict[str, str]:
        """Headers para requisições autenticadas (com Session-Token)."""
        if not self._session_token:
            raise RuntimeError("Sessão não iniciada. Chame connect() antes.")
        return {
            "Content-Type": "application/json",
            "Session-Token": self._session_token,
        }

    def _connect_sync(self) -> bool:
        """Inicia sessão (síncrono, para uso em contextos não-async)."""
        if not self.base_url:
            return False
        if self._use_basic_auth() and not (self.user and self.password):
            return False
        if not self._use_basic_auth() and not (self.app_token and self.user_token):
            return False
        try:
            self._client = httpx.Client(timeout=30.0)
            url = f"{self.base_url}/initSession"
            if not url.endswith("/"):
                url += "/"
            r = self._client.get(url, headers=self._get_init_headers())
            r.raise_for_status()
            data = r.json()
            self._session_token = data.get("session_token")
            return bool(self._session_token)
        except Exception:
            return False

    async def connect(self) -> bool:
        """Inicia sessão na API GLPI via initSession."""
        if not self.base_url:
            return False
        if self._use_basic_auth() and not (self.user and self.password):
            return False
        if not self._use_basic_auth() and not (self.app_token and self.user_token):
            return False
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                url = f"{self.base_url}/initSession"
                if not url.endswith("/"):
                    url += "/"
                r = await client.get(url, headers=self._get_init_headers())
                r.raise_for_status()
                data = r.json()
                self._session_token = data.get("session_token")
                return bool(self._session_token)
        except Exception:
            return False

    def disconnect(self) -> None:
        """Encerra sessão (killSession)."""
        if self._session_token:
            try:
                with httpx.Client(timeout=10.0) as c:
                    c.get(
                        f"{self.base_url}/killSession",
                        headers=self._get_session_headers(),
                    )
            except Exception:
                pass
            self._session_token = None
        if self._client:
            try:
                self._client.close()
            except Exception:
                pass
            self._client = None

    def get_ticket(self, ticket_id: int) -> dict[str, Any] | None:
        """Obtém um ticket pelo ID."""
        if not self._session_token:
            if not self._connect_sync():
                return None
        try:
            r = self._client.get(
                f"{self.base_url}/Ticket/{ticket_id}",
                headers=self._get_session_headers(),
            )
            r.raise_for_status()
            return r.json()
        except Exception:
            return None

    async def get_open_tickets(self) -> list[dict[str, Any]]:
        """Busca chamados abertos (status notold = não resolvidos)."""
        if not self._session_token and not await self.connect():
            return []
        try:
            params = {
                "is_deleted": 0,
                "criteria[0][link]": "AND",
                "criteria[0][field]": 12,
                "criteria[0][searchtype]": "equals",
                "criteria[0][value]": "notold",
            }
            async with httpx.AsyncClient(timeout=30.0) as client:
                r = await client.get(
                    f"{self.base_url}/search/Ticket",
                    params=params,
                    headers=self._get_session_headers(),
                )
                r.raise_for_status()
                data = r.json()
            # GLPI search retorna data como array ou data.rows; campo "2" = ID (searchOption)
            rows = data.get("data") or []
            if isinstance(rows, dict):
                rows = rows.get("rows", [])
            return [
                {"id": row.get("2"), "raw": row}
                for row in rows
                if row.get("2") is not None
            ]
        except Exception:
            return []

    async def get_critical_slas(self) -> list[dict[str, Any]]:
        """Busca tickets com SLA crítico (placeholder - filtrar por SLA)."""
        tickets = await self.get_open_tickets()
        return tickets[:10]

    def update_ticket_status(self, ticket_id: int, status: int) -> bool:
        """Atualiza o status de um ticket."""
        if not self._session_token and not self._connect_sync():
            return False
        try:
            r = self._client.patch(
                f"{self.base_url}/Ticket/{ticket_id}",
                headers=self._get_session_headers(),
                json={"input": {"status": status}},
            )
            r.raise_for_status()
            return True
        except Exception:
            return False
