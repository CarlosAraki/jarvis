"""Base agent interface - defines contract for all integrations."""

from abc import ABC, abstractmethod
from typing import Any


class BaseAgent(ABC):
    """Abstract base class for all integration agents."""

    name: str = "base"

    @abstractmethod
    async def connect(self) -> bool:
        """Establish connection to the external service."""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Close connection."""
        pass
