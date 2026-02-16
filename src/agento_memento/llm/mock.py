from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any


class ScriptedLLM:
    def __init__(
        self,
        *,
        text_responses: Iterable[str] | None = None,
        json_responses: Iterable[Any] | None = None,
    ) -> None:
        self._text_responses = list(text_responses or [])
        self._json_responses = list(json_responses or [])

    def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.1,
        max_tokens: int = 600,
    ) -> str:
        if self._text_responses:
            return self._text_responses.pop(0)
        return "Mock response."

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.0,
        max_tokens: int = 800,
    ) -> Any:
        if self._json_responses:
            return self._json_responses.pop(0)
        return []


class HeuristicLLM:
    def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.1,
        max_tokens: int = 600,
    ) -> str:
        system_lower = system_prompt.lower()
        if "scene memory summary" in system_lower:
            return self._compress(user_prompt, 420)
        if "global memory summary" in system_lower:
            return self._compress(user_prompt, 520)
        return "I can help with that."

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float = 0.0,
        max_tokens: int = 800,
    ) -> Any:
        user_match = re.search(r"User message:\n(.*?)\n\nAssistant message:", user_prompt, re.DOTALL)
        user_text = user_match.group(1).strip() if user_match else user_prompt.strip()
        scene = self._pick_scene(user_text)
        cell_type = self._pick_cell_type(user_text)
        salience = self._pick_salience(user_text)
        return [
            {
                "scene": scene,
                "cell_type": cell_type,
                "salience": salience,
                "content": {"text": user_text[:320]},
            }
        ]

    def _pick_scene(self, text: str) -> str:
        lower = text.lower()
        if any(token in lower for token in ("project", "roadmap", "build", "system")):
            return "project"
        if any(token in lower for token in ("task", "todo", "deadline", "milestone")):
            return "tasks"
        if any(token in lower for token in ("risk", "concern", "failure", "blocker")):
            return "risks"
        if any(token in lower for token in ("preference", "prefer", "like", "dislike")):
            return "preferences"
        return "general"

    def _pick_cell_type(self, text: str) -> str:
        lower = text.lower()
        if "decide" in lower or "decision" in lower:
            return "decision"
        if "prefer" in lower or "like" in lower:
            return "preference"
        if "risk" in lower or "blocker" in lower:
            return "risk"
        if "task" in lower or "todo" in lower or "need to" in lower:
            return "task"
        if "plan" in lower or "build" in lower:
            return "plan"
        return "fact"

    def _pick_salience(self, text: str) -> float:
        lower = text.lower()
        if any(token in lower for token in ("must", "critical", "urgent", "blocker")):
            return 0.9
        if any(token in lower for token in ("important", "key", "core")):
            return 0.75
        return 0.55

    def _compress(self, text: str, max_chars: int) -> str:
        compact = " ".join(text.split())
        return compact[:max_chars]
