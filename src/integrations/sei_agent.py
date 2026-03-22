"""SEI Agent - Web automation for SEI system.

Uses Playwright to login (with organization select), scrape inbox, read process updates, download PDFs.
"""

from pathlib import Path
from typing import Any

from src.integrations.base import BaseAgent


class SEIAgent(BaseAgent):
    """Automatiza SEI via Playwright com suporte ao select de órgão."""

    name = "sei"

    def __init__(
        self,
        base_url: str,
        user: str,
        password: str,
        organization: str = "",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.user = user
        self.password = password
        self.organization = organization  # value do <option> em selOrgao (ex: "8" para HMMG)
        self._page = None
        self._browser = None

    async def connect(self) -> bool:
        """Abre o navegador, acessa a página de login do SEI e realiza o login."""
        try:
            from playwright.async_api import async_playwright

            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(headless=True)
            self._page = await self._browser.new_page()

            await self._page.goto(self.base_url, wait_until="networkidle")

            # Preencher usuário
            user_input = self._page.locator('input[name="txtUsuario"], input#txtUsuario')
            await user_input.fill(self.user)

            # Preencher senha
            pwd_input = self._page.locator('input[name="pwdSenha"], input#pwdSenha, input[type="password"]')
            await pwd_input.fill(self.password)

            # Selecionar órgão (selOrgao)
            if self.organization:
                org_select = self._page.locator('select#selOrgao, select[name="selOrgao"]')
                await org_select.select_option(value=self.organization)

            # Submeter o formulário
            submit_btn = self._page.locator('input[type="submit"], button[type="submit"], input[value="Entrar"]')
            await submit_btn.click()

            await self._page.wait_for_load_state("networkidle")
            return await self._check_logged_in()
        except Exception:
            return False

    async def _check_logged_in(self) -> bool:
        """Verifica se o login foi bem-sucedido (não está mais no formulário de login)."""
        try:
            count = await self._page.locator('input[name="pwdSenha"], input#pwdSenha').count()
            return count == 0
        except Exception:
            return False

    async def disconnect(self) -> None:
        """Fecha o navegador."""
        try:
            if self._browser:
                await self._browser.close()
            if hasattr(self, "_playwright"):
                await self._playwright.stop()
        except Exception:
            pass
        self._page = None
        self._browser = None

    async def get_inbox(self) -> list[dict[str, Any]]:
        """Extrai processos da caixa de entrada."""
        if not self._page:
            return []

        try:
            # Tenta localizar a tabela de processos (estrutura pode variar)
            rows = await self._page.locator("table tbody tr, .tabela-listagem tbody tr").all()
            items = []
            for row in rows:
                cells = await row.locator("td").all()
                if len(cells) >= 2:
                    text = " ".join([await c.text_content() or "" for c in cells])
                    items.append({"raw": text.strip(), "cells": len(cells)})
            return items
        except Exception:
            return []

    async def get_process_updates(self, process_id: str) -> list[dict[str, Any]]:
        """Lê andamentos de um processo."""
        # TODO: Navegar até o processo e extrair andamentos
        return []

    async def download_pdf(self, process_id: str, output_path: Path) -> bool:
        """Baixa o PDF do processo."""
        # TODO: Acionar download e salvar em output_path
        return False
