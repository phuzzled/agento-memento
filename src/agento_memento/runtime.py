from __future__ import annotations

import os
from dataclasses import dataclass

from .agent import WorkerAgent
from .llm import HeuristicLLM, OpenAIChatClient
from .memory_manager import MemoryManager
from .stores.sqlite_store import SQLiteMemoryStore


@dataclass
class RuntimeStack:
    llm: object
    store: SQLiteMemoryStore
    memory: MemoryManager
    agent: WorkerAgent


def build_llm(*, provider: str, model: str, api_key: str | None = None):
    normalized = provider.strip().lower()
    if normalized == "heuristic":
        return HeuristicLLM()
    if normalized == "openai":
        return OpenAIChatClient(model=model, api_key=api_key or os.getenv("OPENAI_API_KEY"))
    raise ValueError(f"Unsupported provider: {provider}")


def build_runtime(
    *,
    db_path: str,
    provider: str = "heuristic",
    model: str = "gpt-4o-mini",
    api_key: str | None = None,
    check_same_thread: bool = True,
    system_prompt: str | None = None,
) -> RuntimeStack:
    llm = build_llm(provider=provider, model=model, api_key=api_key)
    store = SQLiteMemoryStore(db_path, check_same_thread=check_same_thread)
    memory = MemoryManager(store, llm)
    agent = WorkerAgent(llm, memory, system_prompt=system_prompt)
    return RuntimeStack(llm=llm, store=store, memory=memory, agent=agent)
