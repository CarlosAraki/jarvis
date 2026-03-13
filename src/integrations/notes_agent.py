"""Notes Agent - Local directory reader for Obsidian/Markdown.

Parses Markdown files and injects content into vector DB.
"""

from pathlib import Path
from typing import Any

from src.integrations.base import BaseAgent


class NotesAgent(BaseAgent):
    """Reads local Obsidian vault and indexes Markdown to vector store."""

    name = "notes"

    def __init__(self, vault_path: Path) -> None:
        self.vault_path = Path(vault_path)

    async def connect(self) -> bool:
        """Validate vault path exists."""
        return self.vault_path.exists() and self.vault_path.is_dir()

    async def disconnect(self) -> None:
        """No persistent connection."""
        pass

    async def list_markdown_files(self) -> list[Path]:
        """List all .md files in vault (recursive)."""
        # TODO: rglob("*.md")
        return []

    def parse_markdown(self, path: Path) -> dict[str, Any]:
        """Parse frontmatter and content from a Markdown file."""
        # TODO: Parse YAML frontmatter + body
        return {"content": "", "metadata": {}}
