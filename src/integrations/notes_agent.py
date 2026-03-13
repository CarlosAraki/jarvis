"""Notes Agent - Local directory reader for Obsidian/Markdown.

Parses Markdown files and injects content into vector DB.
"""

import hashlib
from pathlib import Path
from typing import Any

import frontmatter

from src.integrations.base import BaseAgent


class NotesAgent(BaseAgent):
    """Reads local Obsidian vault and indexes Markdown to vector store."""

    name = "notes"

    def __init__(self, vault_path: Path | str) -> None:
        self.vault_path = Path(vault_path).expanduser().resolve()

    async def connect(self) -> bool:
        """Validate vault path exists."""
        return self.vault_path.exists() and self.vault_path.is_dir()

    async def disconnect(self) -> None:
        """No persistent connection."""
        pass

    async def list_markdown_files(self) -> list[Path]:
        """List all .md files in vault (recursive), excluding templates and hidden dirs."""
        if not await self.connect():
            return []

        files: list[Path] = []
        for path in self.vault_path.rglob("*.md"):
            rel_parts = path.relative_to(self.vault_path).parts
            # Skip hidden dirs (e.g. .obsidian, .trash)
            if any(part.startswith(".") for part in rel_parts):
                continue
            # Skip templates folder within the vault only
            if "templates" in rel_parts:
                continue
            files.append(path)
        return files

    def parse_markdown(self, path: Path) -> dict[str, Any]:
        """Parse frontmatter and content from a Markdown file.

        Returns:
            dict with keys: content, metadata, path, doc_id
        """
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                post = frontmatter.load(f)
        except Exception:
            return {"content": "", "metadata": {}, "path": str(path), "doc_id": ""}

        content = post.content.strip()
        metadata = dict(post.metadata) if post.metadata else {}

        # Obsidian-specific: add relative path as identifier
        try:
            rel = path.relative_to(self.vault_path)
        except ValueError:
            rel = path.name

        doc_id = hashlib.sha256(str(rel).encode()).hexdigest()[:16]
        metadata["source"] = "obsidian"
        metadata["file_path"] = str(rel)
        metadata["title"] = metadata.get("title") or path.stem

        return {
            "content": content,
            "metadata": metadata,
            "path": str(path),
            "doc_id": doc_id,
        }
