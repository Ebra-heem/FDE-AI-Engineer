"""Read a decision sheet and name the next step. The first open point decides.

Usage: python decide.py sheets/*.json
This is a checklist, not an oracle: the facts on the sheet come from people.
"""

import json
import sys
from pathlib import Path

LEVEL = 3  # attempts without a real gain before we call it a plateau


def next_step(s: dict) -> tuple[str, str]:
    """Return the step and the reason for it, cheapest question first."""
    if not s["golden_set"]:
        return "EVALS", "nobody has measured the problem yet"
    if s["best_score"] >= s["target"]:
        return "STOP", "the target is already met"
    if s["gap"] == "knowledge":
        return "RAG", "facts belong in documents that people can edit"
    if s["gap"] == "calculation":
        return "CODE", "dates, sums and limits have one right answer"
    if s["prompt_attempts"] < LEVEL:
        return "PROMPT", f"only {s['prompt_attempts']} measured prompt attempts"
    if not s["bigger_model_tried"]:
        return "BIGGER MODEL", "a stronger model needs no training data"
    if not s["reason_to_own"]:
        return "STOP", "no volume or consistency need that pays for upkeep"
    if s["checked_examples"] < s["examples_needed"]:
        return "COLLECT", f"{s['checked_examples']} checked examples so far"
    if not s["rights_in_writing"]:
        return "ASK", "nobody has agreed in writing to train on this data"
    if not s["owner"]:
        return "ASK", "no person is named for the next retraining"
    return "FINE-TUNE", "every cheaper step has been tried and measured"


def main(paths: list[str]) -> None:
    for path in paths:
        sheet = json.loads(Path(path).read_text(encoding="utf-8"))
        step, why = next_step(sheet)
        print(f"{step:13}{sheet['name']}: {why}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
