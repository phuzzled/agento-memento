from __future__ import annotations

import argparse

from agento_memento import build_runtime


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the agent memory demo")
    parser.add_argument("--db", default="agento_memento.sqlite3", help="Path to sqlite database")
    parser.add_argument(
        "--provider",
        default="heuristic",
        choices=["heuristic", "openai"],
        help="LLM provider",
    )
    parser.add_argument("--model", default="gpt-4o-mini", help="OpenAI model name")
    args = parser.parse_args()

    runtime = build_runtime(db_path=args.db, provider=args.provider, model=args.model)

    print("Agento Memento demo. Type 'exit' to quit, '/memory' to inspect summaries.")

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

            reply = runtime.agent.answer(user_text)
            print(f"agent> {reply}\n")
    finally:
        runtime.store.close()


if __name__ == "__main__":
    main()
