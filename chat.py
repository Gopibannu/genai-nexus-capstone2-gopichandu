"""Interactive terminal chat with the Veldra incident response agent."""

from __future__ import annotations

import argparse
import uuid

from agent.core import respond


def main() -> None:
    parser = argparse.ArgumentParser(description="Chat with the Veldra incident response agent.")
    parser.add_argument("--user", required=True, help="Employee ID (e.g. E1071)")
    parser.add_argument("--session", default=None, help="Optional session ID to resume")
    args = parser.parse_args()

    session_id = args.session or f"chat-{uuid.uuid4().hex[:8]}"
    print(f"Veldra Incident Response Agent (user={args.user}, session={session_id})")
    print("Type 'exit' or 'quit' to stop.\n")

    while True:
        try:
            message = input(f"{args.user}> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting chat.")
            break

        if not message:
            continue
        if message.lower() in ("exit", "quit"):
            break

        reply = respond(session_id, args.user, message)
        print(f"\nAgent> {reply}\n")

    print(f"Trace saved to: traces/{session_id}.json")


if __name__ == "__main__":
    main()
