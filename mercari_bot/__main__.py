import sys

from openai import OpenAI
from pydantic import ValidationError

from .agent import run_agent
from .config import get_settings


def main() -> None:
    try:
        settings = get_settings()
    except ValidationError:
        print("Missing configuration. Copy .env.example to .env and set OPENAI_API_KEY.", file=sys.stderr)
        raise SystemExit(1)

    client = OpenAI(api_key=settings.openai_api_key)

    print("Mercari shopping assistant. Describe what you'd like to buy (or type 'exit' to quit).")
    while True:
        try:
            user_request = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not user_request:
            continue
        if user_request.lower() in {"exit", "quit"}:
            break

        reply = run_agent(client, settings, user_request)
        print(f"\nAssistant:\n{reply}")


if __name__ == "__main__":
    main()
