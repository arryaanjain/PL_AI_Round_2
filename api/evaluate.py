"""Evaluate the agent against the supplied ground-truth questions."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

if __package__:
    from .agent import PortfolioAgent
    from .database import PROJECT_ROOT, run_read_only_query
    from .tools import exposure_calculator
else:
    from agent import PortfolioAgent
    from database import PROJECT_ROOT, run_read_only_query
    from tools import exposure_calculator


def _canonical_rows(result: dict[str, Any]) -> list[list[Any]]:
    return [[row[column] for column in result["columns"]] for row in result["rows"]]


def evaluate() -> int:
    dataset_path = PROJECT_ROOT / "ground-truths" / "ground_truth_dataset.json"
    questions = json.loads(dataset_path.read_text(encoding="utf-8"))["questions"]
    agent = PortfolioAgent()
    passed = 0

    for item in questions:
        try:
            actual = agent.answer_question(item["question"])
            if item["type"] == "text2sql":
                expected = run_read_only_query(item["ground_truth"]["sql_query"])
                success = actual["tool"] == "sql_query" and _canonical_rows(actual) == _canonical_rows(expected)
            else:
                portfolio_name = item["ground_truth"]["parameters"]["portfolio_name"]
                expected = exposure_calculator(portfolio_name)
                success = (
                    actual["tool"] == "exposure_calculator"
                    and actual["portfolio_name"] == expected["portfolio_name"]
                    and actual["exposures"] == expected["exposures"]
                )
        except Exception as exc:
            success = False
            actual = {"error": str(exc)}

        passed += int(success)
        marker = "PASS" if success else "FAIL"
        print(f"[{marker}] {item['id']:02d} · {item['question']}")
        if not success:
            print(f"       {actual}")

    print(f"\nScore: {passed}/{len(questions)} ({passed / len(questions):.0%})")
    return 0 if passed == len(questions) else 1


if __name__ == "__main__":
    raise SystemExit(evaluate())
