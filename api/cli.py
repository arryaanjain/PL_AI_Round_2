"""Command-line interface for the portfolio agent."""

from __future__ import annotations

import argparse
import json

if __package__:
    from .agent import PortfolioAgent
else:
    from agent import PortfolioAgent


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask questions about the portfolio dataset.")
    parser.add_argument("question", nargs="*", help="Question to answer (omit for interactive mode).")
    args = parser.parse_args()
    agent = PortfolioAgent()

    if args.question:
        print(json.dumps(agent.answer_question(" ".join(args.question)), indent=2))
        return

    print("Portfolio Analytics Agent. Type 'quit' to exit.")
    while True:
        try:
            question = input("\nAsk> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if question.lower() in {"quit", "exit"}:
            break
        try:
            result = agent.answer_question(question)
            print(result["answer"])
            print(json.dumps(result, indent=2))
        except (ValueError, RuntimeError) as exc:
            print(f"Error: {exc}")


if __name__ == "__main__":
    main()
