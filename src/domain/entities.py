"""Domain entities - core business objects."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class AlertPriority(str, Enum):
    """Priority levels for alerts."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class Alert:
    """Represents an operational alert."""

    id: Optional[str]
    source: str
    title: str
    description: str
    priority: AlertPriority
    created_at: datetime
    metadata: dict


@dataclass
class Document:
    """Document for vector store indexing."""

    id: str
    content: str
    metadata: dict
    source: str
