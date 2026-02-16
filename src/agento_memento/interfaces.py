from __future__ import annotations

from typing import Any, Protocol

from .models import MemoryCell, MemoryCellRecord, SceneSummary


class LLMClient(Protocol):
    def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.1,
        max_tokens: int = 600,
    ) -> str:
        ...

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.0,
        max_tokens: int = 800,
    ) -> Any:
        ...


class MemoryStore(Protocol):
    def insert_cells(self, cells: list[MemoryCell]) -> int:
        ...

    def search_cells(self, query: str, *, limit: int = 8) -> list[MemoryCellRecord]:
        ...

    def cells_for_scene(self, scene: str, *, limit: int = 60) -> list[MemoryCellRecord]:
        ...

    def get_scene_summary(self, scene: str) -> SceneSummary | None:
        ...

    def upsert_scene_summary(self, scene: str, summary: str, *, cell_count: int) -> None:
        ...

    def list_scene_summaries(self, *, limit: int | None = None) -> list[SceneSummary]:
        ...

    def get_global_summary(self) -> str:
        ...

    def set_global_summary(self, summary: str) -> None:
        ...
