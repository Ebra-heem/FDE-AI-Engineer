"""Run the classifier on a labelled test set.

Usage: PYTHONPATH=../ch06 python evaluate.py test_set.jsonl
Exit codes: 0 = every case passed, 1 = at least one failed
"""
import json
import sys
from pathlib import Path

from classifier import classify
from llm_client import LLMClient, LLMError


def check(client, case):
    """Return a list of differences; an empty list means the case passed."""
    try:
        label = classify(client, case["message"])
    except LLMError as err:
        return [f"call failed: {err.kind}"]
    if label is None:
        got = {"category": "needs_human", "urgent": False, "order_id": None}
    else:
        got = {"category": label.category, "urgent": label.urgent,
               "order_id": label.order_id}
    return [f"{key}: expected {case[key]}, got {got[key]}"
            for key in got if got[key] != case[key]]


def main(argv):
    if len(argv) != 2:
        print("Usage: python evaluate.py <test_set.jsonl>", file=sys.stderr)
        return 2
    lines = Path(argv[1]).read_text(encoding="utf-8").splitlines()
    cases = [json.loads(line) for line in lines if line.strip()]
    client, failed = LLMClient(), 0
    for case in cases:
        problems = check(client, case)
        failed += bool(problems)
        if problems:
            print(f"FAIL {case['id']} {'; '.join(problems)}")
    print(f"{len(cases) - failed}/{len(cases)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
