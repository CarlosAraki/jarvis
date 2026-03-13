"""SEI Agent - Web automation for SEI system.

Uses Playwright/Selenium to login, scrape inbox, read process updates, download PDFs.
"""

from pathlib import Path
from typing import Any

from src.integrations.base import BaseAgent


class SEIAgent(BaseAgent):
    """Automates SEI via browser automation (Playwright)."""

    name = "sei"

    def __init__(self, base_url: str, user: str, password: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.user = user
        self.password = password
        # self.browser = None  # Playwright browser instance

    async def connect(self) -> bool:
        """Launch browser and navigate to SEI login."""
        # TODO: playwright.chromium.launch() -> login
        return True

    async def disconnect(self) -> None:
        """Close browser."""
        pass

    async def get_inbox(self) -> list[dict[str, Any]]:
        """Scrape inbox and return list of processes."""
        # TODO: Parse table from SEI inbox page
        return []

    async def get_process_updates(self, process_id: str) -> list[dict[str, Any]]:
        """Read andamentos (updates) of a process."""
        # TODO: Navigate to process, extract andamentos
        return []

    async def download_pdf(self, process_id: str, output_path: Path) -> bool:
        """Download process PDF to output_path."""
        # TODO: Trigger download, save to output_path
        return False
