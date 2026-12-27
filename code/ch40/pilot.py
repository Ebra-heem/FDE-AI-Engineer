"""Reads the review log of a pilot. Usage: python pilot.py [first_answer_hours]

review.jsonl  one line for each draft: week, topic, who, action, draft, final, seconds
audit.jsonl   sent answers that a second person has read again: id, week, right
"""

import json
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from statistics import median

HURRY = 4  # seconds. Nobody reads a ticket and an answer in less


def load(name: str) -> list[dict]:
    lines = Path(name).read_text("utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def share(rows: list[dict], action: str = "sent") -> float:
    return sum(r["action"] == action for r in rows) / len(rows) if rows else 0.0


def by(rows: list[dict], key: str) -> dict:
    groups = defaultdict(list)
    for row in rows:
        groups[row[key]].append(row)
    return dict(sorted(groups.items()))


def hurried(rows: list[dict]) -> set[str]:
    """People whose usual look is too short to be a check."""
    return {
        who
        for who, mine in by(rows, "who").items()
        if median(r["seconds"] for r in mine) < HURRY
    }


def size_of_edit(row: dict) -> str:
    same = SequenceMatcher(None, row["draft"], row["final"]).ratio()
    return "small" if same > 0.8 else "large"


def verdict(goals: list[dict], seen: dict) -> list[tuple[str, str, float | None]]:
    """Missing numbers are "unknown". Unknown is not a pass."""
    out = []
    for goal in goals:
        value = seen.get(goal["name"])
        if value is None:
            out.append((goal["name"], "unknown", None))
            continue
        good = value >= goal.get("at_least", value) and value <= goal.get(
            "at_most", value
        )
        out.append((goal["name"], "met" if good else "NOT met", value))
    return out


def main(first_answer_hours: float | None = None) -> None:
    plan = json.loads(Path("criteria.json").read_text("utf-8"))
    rows, audit = load("review.jsonl"), load("audit.jsonl")
    print("week  sent  edited  thrown  passed on")
    for week, part in by(rows, "week").items():
        kinds = ("sent", "edited", "thrown_away", "passed_on")
        print(f"{week:>4}", *(f"{share(part, kind):>6.0%}" for kind in kinds))
    last = [r for r in rows if r["week"] in plan["weeks"]]
    print("\nweeks", *plan["weeks"], "by topic, sent unchanged")
    for topic, part in by(last, "topic").items():
        print(f"  {topic:10}{share(part):>5.0%} of {len(part)}")
    print("by reviewer")
    for who, part in by(last, "who").items():
        wait = median(r["seconds"] for r in part)
        print(f"  {who:10}{share(part):>5.0%}, looks for {wait:.0f} seconds")
    edits = Counter(size_of_edit(r) for r in last if r["action"] == "edited")
    print("edits:", dict(edits))
    fast = hurried(last)
    careful = [r for r in last if r["who"] not in fast]
    who = {r["id"]: r["who"] for r in last}
    checked = [a | {"who": who[a["id"]]} for a in audit if a["id"] in who]
    print("read again")
    for name, part in by(checked, "who").items():
        print(f"  {name:10}{sum(not a['right'] for a in part)} of {len(part)} wrong")
    wrong = sum(not a["right"] for a in checked) / len(checked) if checked else None
    print(
        f"\nall reviewers {share(last):.0%}, without {sorted(fast)} {share(careful):.0%}"
    )
    seen = {
        "sent_unchanged": share(careful) if careful else None,
        "wrong_sent": wrong,
        "first_answer_hours": first_answer_hours,
    }
    for name, result, value in verdict(plan["goals"], seen):
        print(f"{result:8} {name} {'' if value is None else round(value, 3)}")


if __name__ == "__main__":
    main(*(float(x) for x in sys.argv[1:2]))
