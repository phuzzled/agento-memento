from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class CellType(str, Enum):
    FACT = "fact"
    PLAN = "plan"
    PREFERENCE = "preference"
    DECISION = "decision"
    TASK = "task"
    RISK = "risk"
    CONSTRAINT = "constraint"
    NOTE = "note"


@dataclass(frozen=True)
class MemoryCell:
    scene: str
    cell_type: str
    salience: float
    content: Any
    fingerprint: str


@dataclass(frozen=True)
class MemoryCellRecord:
    id: int
    scene: str
    cell_type: str
    salience: float
    content: Any
    fingerprint: str
    created_at: str


@dataclass(frozen=True)
class SceneSummary:
    scene: str
    summary: str
    updated_at: str
    cell_count: int


def utc_now_iso() -> str:
    return datetime.now(tz=timezone.utc).isoformat()


def clamp_salience(value: float) -> float:
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return value
