from agento_memento import MemoryManager, SQLiteMemoryStore, WorkerAgent
from agento_memento.llm import ScriptedLLM


def test_memory_update_builds_scene_and_global_summaries() -> None:
    llm = ScriptedLLM(
        json_responses=[
            {
                "cells": [
                    {
                        "scene": "project",
                        "cell_type": "plan",
                        "salience": 0.9,
                        "content": {"text": "Build a system-agnostic memory service"},
                    },
                    {
                        "scene": "project",
                        "cell_type": "task",
                        "salience": 0.7,
                        "content": {"text": "Support pluggable LLM providers"},
                    },
                ]
            }
        ],
        text_responses=[
            "Project scene summary.",
            "Global memory summary.",
        ],
    )

    store = SQLiteMemoryStore(":memory:")
    memory = MemoryManager(store, llm)
    scenes = memory.update_from_turn("Build long-term memory", "I will scaffold it")

    assert scenes == ["project"]
    assert store.get_scene_summary("project") is not None
    assert store.get_scene_summary("project").summary == "Project scene summary."
    assert store.get_global_summary() == "Global memory summary."

    recalled = store.search_cells("pluggable provider", limit=4)
    assert recalled
    assert recalled[0].scene == "project"


def test_agent_answer_updates_memory() -> None:
    llm = ScriptedLLM(
        text_responses=[
            "Agent reply.",
            "Scene summary after reply.",
            "Global summary after reply.",
        ],
        json_responses=[
            {
                "cells": [
                    {
                        "scene": "preferences",
                        "cell_type": "preference",
                        "salience": 0.8,
                        "content": {"text": "User prefers system-agnostic architecture"},
                    }
                ]
            }
        ],
    )

    store = SQLiteMemoryStore(":memory:")
    memory = MemoryManager(store, llm)
    agent = WorkerAgent(llm, memory)

    reply = agent.answer("Please keep this system provider-neutral.")
    assert reply == "Agent reply."

    summary = store.get_scene_summary("preferences")
    assert summary is not None
    assert summary.summary == "Scene summary after reply."
    assert store.get_global_summary() == "Global summary after reply."


def test_agent_answer_with_updates_returns_scene_names() -> None:
    llm = ScriptedLLM(
        text_responses=[
            "Agent reply.",
            "Project scene summary.",
            "Global memory summary.",
        ],
        json_responses=[
            {
                "cells": [
                    {
                        "scene": "project",
                        "cell_type": "plan",
                        "salience": 0.9,
                        "content": {"text": "Plan rollout in two phases"},
                    }
                ]
            }
        ],
    )

    store = SQLiteMemoryStore(":memory:")
    memory = MemoryManager(store, llm)
    agent = WorkerAgent(llm, memory)

    reply, touched = agent.answer_with_updates("Create a phased rollout plan.")
    assert reply == "Agent reply."
    assert touched == ["project"]
