from __future__ import annotations

from .interfaces import LLMClient
from .memory_manager import MemoryManager


class WorkerAgent:
    def __init__(
        self,
        llm: LLMClient,
        memory: MemoryManager,
        *,
        system_prompt: str | None = None,
    ) -> None:
        self.llm = llm
        self.memory = memory
        self.system_prompt = system_prompt or (
            "You are a memory-aware assistant. "
            "Use provided memory context when relevant, but prioritize correctness and current user intent."
        )

    def answer(self, user_input: str) -> str:
        reply, _ = self.answer_with_updates(user_input)
        return reply

    def answer_with_updates(self, user_input: str) -> tuple[str, list[str]]:
        memory_context = self.memory.build_context(user_input)
        user_prompt = (
            "Memory context:\n"
            f"{memory_context}\n\n"
            "Current user input:\n"
            f"{user_input}"
        )

        assistant_reply = self.llm.generate_text(
            self.system_prompt,
            user_prompt,
            temperature=0.2,
            max_tokens=700,
        ).strip()

        touched_scenes = self.memory.update_from_turn(user_input, assistant_reply)
        return assistant_reply, touched_scenes
