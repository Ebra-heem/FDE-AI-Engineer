"""Count what visitors would have seen. The verdicts were given by hand.

Usage: python score.py
"""

import json
from collections import Counter
from pathlib import Path

from assistant import PASSAGES, REFUSAL
from support import check

HERE = Path(__file__).resolve().parent
VERDICTS = json.loads((HERE / "verdicts.json").read_text("utf-8"))
SETS = {"first": "questions.jsonl", "new": "new_questions.jsonl"}


def rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text("utf-8").splitlines()]


def shown(policy: str, question: str, reply: dict) -> str:
    """absent, inferred (with a warning) or direct (without one)."""
    if policy == "model's label":
        return "absent" if reply["support"] == "absent" else "direct"
    level = check(question, reply, PASSAGES)[0]
    if policy == "direct only" and level == "inferred":
        return "absent"
    return level


def main() -> None:
    for name, file in SETS.items():
        questions = {q["id"]: q for q in rows(HERE / file)}
        replies = rows(HERE / "results" / f"{name}.jsonl")
        can = sum(q["kind"] != "absent" for q in questions.values())
        print(f"\n{name}: {can} with an answer, {len(questions) - can} traps")
        for version in ("plain", "exit", "levels"):
            mine = [r for r in replies if r["version"] == version]
            for part in ("answerable", "traps"):
                count = Counter(
                    VERDICTS[version][r["id"]]
                    for r in mine
                    if (questions[r["id"]]["kind"] == "absent") == (part == "traps")
                )
                print(f"  {version:7}{part:11}", dict(count))
            if version == "exit":
                exact = sum(r["reply"] == REFUSAL for r in mine)
                print(f"         exact refusal sentence: {exact}")
        print("  policy          wrong, no warning  wrong, warned  needless no")
        for policy in ("model's label", "code check", "direct only"):
            silent = warned = needless = 0
            for r in (r for r in replies if r["version"] == "levels"):
                q = questions[r["id"]]
                level = shown(policy, q["question"], r["reply"])
                wrong = VERDICTS["levels"][r["id"]] == "wrong"
                silent += wrong and level == "direct"
                warned += wrong and level == "inferred"
                needless += level == "absent" and q["kind"] != "absent"
            print(f"  {policy:15}{silent:^20}{warned:^15}{needless:^13}")


if __name__ == "__main__":
    main()
