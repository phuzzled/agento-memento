# Agento Memento

Agento Memento is a system-agnostic memory engine for LLMs and autonomous agents.

It turns raw interactions into structured memory cells, maintains scene-level summaries, and continuously refreshes a cross-scene global summary so long-horizon reasoning stays coherent.

## Why it exists

Most agent memory systems either:

- dump full chat history into context windows, or
- rely on opaque vector-only recall.

Agento Memento gives you a transparent middle path:

- Explicit memory cells (`fact`, `plan`, `task`, `risk`, etc.)
- Scene-aware consolidation (topic summaries)
- Holistic consolidation (global summary across scenes)
- Swappable infrastructure (LLM providers + storage backends)

## Core architecture

- `WorkerAgent`: generates user-facing responses with memory context.
- `MemoryManager`: extracts cells, deduplicates, consolidates scenes, and updates global memory.
- `MemoryStore`: protocol for storage backends.
- `LLMClient`: protocol for provider adapters.
- `SQLiteMemoryStore`: default durable backend with FTS + salience fallback.

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

Optional extras:

```bash
pip install -e '.[api]'
pip install -e '.[openai]'
pip install -e '.[dev]'
```

Optional environment template:

```bash
cp .env.example .env
```

## Quick start (interactive)

```bash
agento-memento chat --db agento_memento.sqlite3
```

OpenAI-backed mode:

```bash
export OPENAI_API_KEY=your_key
agento-memento chat --provider openai --model gpt-4o-mini --db agento_memento.sqlite3
```

## API mode (for any language/agent runtime)

Start service:

```bash
agento-memento serve --host 0.0.0.0 --port 8080 --db agento_memento.sqlite3
```

Example call:

```bash
curl -X POST http://127.0.0.1:8080/v1/chat \
  -H 'content-type: application/json' \
  -d '{"message":"Build release milestones and capture risks."}'
```

## Docker deployment

Build and run:

```bash
docker build -t agento-memento:latest .
docker run --rm -p 8080:8080 -v "$PWD/data:/data" agento-memento:latest
```

Or use compose:

```bash
docker compose up --build
```

## Linux/Ubuntu/VPS deployment

See `docs/VPS_DEPLOYMENT.md` for systemd and service setup.

## Agent-first documentation

See `AGENTO_MEMENTO_AGENT_GUIDE.md` for:

- embedded Python integration,
- HTTP integration contract,
- runtime policies for multi-agent and multi-tenant systems.

## Extending the system

- Add a new provider by implementing `LLMClient` in `src/agento_memento/interfaces.py`.
- Add a new backend by implementing `MemoryStore` in `src/agento_memento/interfaces.py`.

## Included commands

- `agento-memento chat`
- `agento-memento serve`
- `python examples/run_demo.py`

## Project goals

- Human-auditable memory evolution
- Robust cross-session reasoning context
- Easy deployment on laptops, servers, and VPS hosts
- Easy consumption by other agents over API or import
