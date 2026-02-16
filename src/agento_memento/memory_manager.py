from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from .interfaces import LLMClient, MemoryStore
from .models import CellType, MemoryCell, MemoryCellRecord, clamp_salience


class MemoryManager:
    def __init__(
        self,
        store: MemoryStore,
        llm: LLMClient,
        *,
        max_cells_per_scene: int = 60,
        scene_summary_word_limit: int = 120,
        global_summary_word_limit: int = 220,
    ) -> None:
        self.store = store
        self.llm = llm
        self.max_cells_per_scene = max_cells_per_scene
        self.scene_summary_word_limit = scene_summary_word_limit
        self.global_summary_word_limit = global_summary_word_limit

    def extract_cells(self, user_text: str, assistant_text: str) -> list[MemoryCell]:
        system_prompt = (
            "You are a memory extraction engine. "
            "Return only JSON with a top-level key `cells` that maps to an array. "
            "Each cell needs: scene, cell_type, salience, content."
        )
        user_prompt = (
            "Convert the interaction into compact, reusable memory.\n\n"
            "Rules:\n"
            "- scene: short topic slug\n"
            "- cell_type: fact, plan, preference, decision, task, risk, constraint, note\n"
            "- salience: number between 0 and 1\n"
            "- content: objective compressed object\n"
            "- include only durable knowledge\n\n"
            f"User message:\n{user_text}\n\n"
            f"Assistant message:\n{assistant_text}\n"
        )

        raw = self.llm.generate_json(system_prompt, user_prompt, temperature=0.0, max_tokens=900)
        if isinstance(raw, dict):
            payload = raw.get("cells", [])
        elif isinstance(raw, list):
            payload = raw
        else:
            payload = []

        cells = [self._normalize_cell(cell) for cell in payload if isinstance(cell, dict)]
        return [cell for cell in cells if cell is not None]

    def update_from_turn(self, user_text: str, assistant_text: str) -> list[str]:
        cells = self.extract_cells(user_text, assistant_text)

        if not cells:
            fallback = {
                "text": user_text[:220],
                "kind": "conversation_trace",
            }
            cells = [self._make_cell(scene="general", cell_type=CellType.NOTE.value, salience=0.2, content=fallback)]

        self.store.insert_cells(cells)
        touched_scenes = sorted({cell.scene for cell in cells})

        for scene in touched_scenes:
            self.consolidate_scene(scene)

        self.consolidate_global_summary()
        return touched_scenes

    def consolidate_scene(self, scene: str) -> None:
        cells = self.store.cells_for_scene(scene, limit=self.max_cells_per_scene)
        if not cells:
            return

        previous = self.store.get_scene_summary(scene)
        previous_text = previous.summary if previous else ""

        cell_lines = "\n".join(self._cell_to_line(cell) for cell in cells)
        system_prompt = (
            "You write stable scene memory summaries. "
            "Keep continuity with previous summary and integrate new details. "
            f"Limit to roughly {self.scene_summary_word_limit} words."
        )
        user_prompt = (
            f"Scene: {scene}\n\n"
            f"Previous scene summary:\n{previous_text or '(none)'}\n\n"
            f"Cells (ranked):\n{cell_lines}\n\n"
            "Output a concise summary optimized for future reasoning."
        )

        summary = self.llm.generate_text(system_prompt, user_prompt, temperature=0.05, max_tokens=300).strip()
        self.store.upsert_scene_summary(scene, summary, cell_count=len(cells))

    def consolidate_global_summary(self) -> None:
        scenes = self.store.list_scene_summaries(limit=120)
        if not scenes:
            self.store.set_global_summary("")
            return

        previous = self.store.get_global_summary()
        scene_lines = "\n".join(f"[{scene.scene}] {scene.summary}" for scene in scenes)

        system_prompt = (
            "You write a global memory summary across scenes. "
            "Preserve continuity with the previous global summary, highlight cross-scene links, "
            f"and keep the result under roughly {self.global_summary_word_limit} words."
        )
        user_prompt = (
            f"Previous global summary:\n{previous or '(none)'}\n\n"
            f"Scene summaries:\n{scene_lines}\n\n"
            "Output a single cohesive summary for long-horizon planning and reasoning."
        )

        summary = self.llm.generate_text(system_prompt, user_prompt, temperature=0.05, max_tokens=500).strip()
        self.store.set_global_summary(summary)

    def build_context(self, query: str, *, cell_limit: int = 8, scene_limit: int = 4) -> str:
        recalled = self.store.search_cells(query, limit=cell_limit)
        scene_order: list[str] = []
        for cell in recalled:
            if cell.scene not in scene_order:
                scene_order.append(cell.scene)
            if len(scene_order) >= scene_limit:
                break

        scene_blocks: list[str] = []
        for scene in scene_order:
            scene_summary = self.store.get_scene_summary(scene)
            if scene_summary:
                scene_blocks.append(f"[{scene}] {scene_summary.summary}")

        global_summary = self.store.get_global_summary()
        recalled_lines = "\n".join(self._cell_to_line(cell) for cell in recalled)
        scene_summary_lines = "\n".join(scene_blocks) if scene_blocks else "(none)"

        return (
            "Global summary:\n"
            f"{global_summary or '(none)'}\n\n"
            "Relevant scene summaries:\n"
            f"{scene_summary_lines}\n\n"
            "Recalled memory cells:\n"
            f"{recalled_lines or '(none)'}"
        )

    def _normalize_cell(self, raw_cell: dict[str, Any]) -> MemoryCell | None:
        scene = self._normalize_scene(str(raw_cell.get("scene", "general")))
        cell_type = str(raw_cell.get("cell_type", CellType.FACT.value)).lower().strip()
        if cell_type not in {cell.value for cell in CellType}:
            cell_type = CellType.FACT.value

        salience_raw = raw_cell.get("salience", 0.5)
        try:
            salience = clamp_salience(float(salience_raw))
        except (TypeError, ValueError):
            salience = 0.5

        content = raw_cell.get("content", {})
        if isinstance(content, str):
            content = {"text": content.strip()}
        elif isinstance(content, list):
            content = {"items": content}
        elif not isinstance(content, dict):
            content = {"value": str(content)}

        if not content:
            return None

        return self._make_cell(scene=scene, cell_type=cell_type, salience=salience, content=content)

    def _make_cell(self, *, scene: str, cell_type: str, salience: float, content: Any) -> MemoryCell:
        fingerprint_payload = {
            "scene": scene,
            "cell_type": cell_type,
            "content": content,
        }
        fingerprint = hashlib.sha1(
            json.dumps(fingerprint_payload, sort_keys=True, ensure_ascii=True).encode("utf-8")
        ).hexdigest()
        return MemoryCell(
            scene=scene,
            cell_type=cell_type,
            salience=salience,
            content=content,
            fingerprint=fingerprint,
        )

    def _normalize_scene(self, scene: str) -> str:
        cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", scene.strip().lower())
        cleaned = cleaned.strip("-")
        return cleaned or "general"

    def _cell_to_line(self, cell: MemoryCellRecord) -> str:
        content = json.dumps(cell.content, sort_keys=True, ensure_ascii=True)
        return f"- ({cell.scene}/{cell.cell_type}, salience={cell.salience:.2f}) {content}"
