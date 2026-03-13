"""Calendar Agent - .ics / CalDAV / Google / Outlook.

Reads events from calendar sources.
"""

from datetime import datetime
from pathlib import Path
from typing import Any

from src.integrations.base import BaseAgent


class CalendarAgent(BaseAgent):
    """Reads calendar events from .ics, CalDAV, or provider APIs."""

    name = "calendar"

    def __init__(
        self,
        ics_path: Path | None = None,
        caldav_url: str | None = None,
    ) -> None:
        self.ics_path = Path(ics_path) if ics_path else None
        self.caldav_url = caldav_url

    async def connect(self) -> bool:
        """Validate calendar source is reachable."""
        if self.ics_path:
            return self.ics_path.exists()
        return bool(self.caldav_url)

    async def disconnect(self) -> None:
        """No persistent connection for file-based; close CalDAV if used."""
        pass

    async def get_events(
        self,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[dict[str, Any]]:
        """Fetch events in date range."""
        # TODO: Parse .ics or query CalDAV/Google/Outlook
        return []
