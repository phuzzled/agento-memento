from __future__ import annotations

import os
import threading
from typing import Any

from .runtime import RuntimeStack, build_runtime


class APIDependencyError(RuntimeError):
    pass


def _require_fastapi():
    try:
        from fastapi import FastAPI, HTTPException
        from pydantic import BaseModel
    except ImportError as exc:
        raise APIDependencyError(
            "FastAPI dependencies are not installed. Install with `pip install 'agento-memento[api]'`."
        ) from exc
    return FastAPI, HTTPException, BaseModel


def create_app(
    *,
    db_path: str,
    provider: str = "heuristic",
    model: str = "gpt-4o-mini",
    api_key: str | None = None,
) -> Any:
    FastAPI, HTTPException, BaseModel = _require_fastapi()

    app = FastAPI(
        title="Agento Memento API",
        version="0.2.0",
        description="System-agnostic long-term memory service for agent runtimes.",
    )

    runtime = build_runtime(
        db_path=db_path,
        provider=provider,
        model=model,
        api_key=api_key,
        check_same_thread=False,
    )
    lock = threading.Lock()

    class ChatRequest(BaseModel):
        message: str

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/v1/chat")
    def chat(payload: ChatRequest) -> dict[str, Any]:
        message = payload.message.strip()
        if not message:
            raise HTTPException(status_code=400, detail="message cannot be empty")

        with lock:
            reply, touched_scenes = runtime.agent.answer_with_updates(message)

        return {
            "reply": reply,
            "touched_scenes": touched_scenes,
        }

    @app.get("/v1/memory")
    def memory_overview(limit: int = 20) -> dict[str, Any]:
        capped_limit = max(1, min(limit, 200))
        with lock:
            scenes = runtime.store.list_scene_summaries(limit=capped_limit)
            global_summary = runtime.store.get_global_summary()

        return {
            "global_summary": global_summary,
            "scenes": [
                {
                    "scene": scene.scene,
                    "summary": scene.summary,
                    "updated_at": scene.updated_at,
                    "cell_count": scene.cell_count,
                }
                for scene in scenes
            ],
        }

    @app.get("/v1/memory/scenes/{scene}")
    def scene_detail(scene: str, limit: int = 25) -> dict[str, Any]:
        capped_limit = max(1, min(limit, 100))
        with lock:
            summary = runtime.store.get_scene_summary(scene)
            if summary is None:
                raise HTTPException(status_code=404, detail="scene not found")
            cells = runtime.store.cells_for_scene(scene, limit=capped_limit)

        return {
            "scene": summary.scene,
            "summary": summary.summary,
            "updated_at": summary.updated_at,
            "cell_count": summary.cell_count,
            "cells": [
                {
                    "id": cell.id,
                    "cell_type": cell.cell_type,
                    "salience": cell.salience,
                    "content": cell.content,
                    "created_at": cell.created_at,
                }
                for cell in cells
            ],
        }

    @app.on_event("shutdown")
    def shutdown_event() -> None:
        with lock:
            runtime.store.close()

    app.state.runtime = runtime
    return app


def create_app_from_env() -> Any:
    return create_app(
        db_path=os.getenv("AGENTO_MEMENTO_DB", "agento_memento.sqlite3"),
        provider=os.getenv("AGENTO_MEMENTO_PROVIDER", "heuristic"),
        model=os.getenv("AGENTO_MEMENTO_MODEL", "gpt-4o-mini"),
        api_key=os.getenv("OPENAI_API_KEY"),
    )


try:
    app = create_app_from_env()
except APIDependencyError:
    app = None
