# Agento Memento Agent Guide

This file is for LLM runtimes and autonomous agents that need to use Agento Memento as an external memory layer.

## Objective

Use Agento Memento to convert chat turns into reusable memory cells and to fetch holistic context before answering.

## Install

```bash
pip install agento-memento
```

For API hosting:

```bash
pip install 'agento-memento[api]'
```

For OpenAI-backed extraction/summary:

```bash
pip install 'agento-memento[openai]'
```

## Runtime modes

- Embedded mode: import as Python package and run inside your agent process.
- Service mode: call the HTTP API from any language/runtime.

## Embedded integration (Python)

```python
from agento_memento import build_runtime

runtime = build_runtime(
    db_path="agento_memento.sqlite3",
    provider="heuristic",  # or "openai"
    model="gpt-4o-mini",
)

reply, touched_scenes = runtime.agent.answer_with_updates("Plan this release in phases.")
print(reply)
```

## HTTP integration

Start the API server:

```bash
agento-memento serve --host 0.0.0.0 --port 8080 --db agento_memento.sqlite3
```

### Endpoints

- `GET /health`
- `POST /v1/chat`
- `GET /v1/memory`
- `GET /v1/memory/scenes/{scene}`

### Request/response contract

`POST /v1/chat`

```json
{
  "message": "User message text"
}
```

Response:

```json
{
  "reply": "Assistant response",
  "touched_scenes": ["project", "tasks"]
}
```

`GET /v1/memory` returns global summary and all scene summaries.

## Agent orchestration pattern

1. Send current user message to Agento Memento (embedded or HTTP).
2. Use returned `reply` or memory context in your own reasoning layer.
3. Repeat per turn so scene/global summaries stay up to date.

## Recommended operating policy

- Keep one SQLite file per user, workspace, or agent persona.
- For multi-tenant systems, isolate by database path.
- Use provider `heuristic` for offline mode and CI.
- Use provider `openai` when you need richer extraction/consolidation quality.

## Environment variables

- `AGENTO_MEMENTO_DB`
- `AGENTO_MEMENTO_PROVIDER`
- `AGENTO_MEMENTO_MODEL`
- `OPENAI_API_KEY` (only for OpenAI provider)
