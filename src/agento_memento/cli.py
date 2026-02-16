from __future__ import annotations

import argparse

from .api import APIDependencyError, create_app
from .runtime import build_runtime


def _add_runtime_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--db", default="agento_memento.sqlite3", help="Path to SQLite database")
    parser.add_argument(
        "--provider",
        default="heuristic",
        choices=["heuristic", "openai"],
        help="LLM provider",
    )
    parser.add_argument("--model", default="gpt-4o-mini", help="Model name for provider-backed runs")


def run_chat(args: argparse.Namespace) -> int:
    runtime = build_runtime(
        db_path=args.db,
        provider=args.provider,
        model=args.model,
    )

    print("Agento Memento interactive mode. Type 'exit' to quit, '/memory' to inspect summaries.")
    try:
        while True:
            user_text = input("you> ").strip()
            if user_text.lower() in {"exit", "quit"}:
                break

            if user_text == "/memory":
                print("\nGlobal summary:")
                print(runtime.store.get_global_summary() or "(none)")
                print("\nScenes:")
                for scene in runtime.store.list_scene_summaries():
                    print(f"- {scene.scene}: {scene.summary}")
                print()
                continue

            reply, touched = runtime.agent.answer_with_updates(user_text)
            print(f"agent> {reply}")
            print(f"memory> updated scenes: {', '.join(touched) if touched else '(none)'}\n")
    finally:
        runtime.store.close()

    return 0


def run_server(args: argparse.Namespace) -> int:
    try:
        import uvicorn
    except ImportError as exc:
        raise SystemExit("uvicorn is not installed. Install with `pip install 'agento-memento[api]'`.") from exc

    try:
        app = create_app(
            db_path=args.db,
            provider=args.provider,
            model=args.model,
        )
    except APIDependencyError as exc:
        raise SystemExit(str(exc)) from exc

    uvicorn.run(app, host=args.host, port=args.port, log_level=args.log_level)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="agento-memento", description="Agento Memento CLI")
    subparsers = parser.add_subparsers(dest="command")

    chat_parser = subparsers.add_parser("chat", help="Run interactive chat loop")
    _add_runtime_arguments(chat_parser)

    serve_parser = subparsers.add_parser("serve", help="Run HTTP API server")
    _add_runtime_arguments(serve_parser)
    serve_parser.add_argument("--host", default="0.0.0.0", help="Bind host")
    serve_parser.add_argument("--port", type=int, default=8080, help="Bind port")
    serve_parser.add_argument(
        "--log-level",
        default="info",
        choices=["critical", "error", "warning", "info", "debug", "trace"],
        help="Server log level",
    )

    args = parser.parse_args()
    command = args.command or "chat"

    if command == "chat":
        return run_chat(args)
    if command == "serve":
        return run_server(args)

    parser.error(f"Unsupported command: {command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
