"""Three tests for each idea: pain, data, number. Usage: python pick.py ideas.json

null means "we do not know yet". That is a question for tomorrow, not a no.
"""

import json
import sys
from pathlib import Path

MIN_HOURS = 10  # hours a week that the problem must cost
MAX_ACCESS_DAYS = 10  # a first build cannot wait longer than this


def hours(idea: dict) -> float | None:
    if idea["per_week"] is None or idea["minutes_each"] is None:
        return None
    return idea["per_week"] * idea["minutes_each"] / 60


def judge(idea: dict) -> tuple[str, list[str]]:
    """Returns "yes", "ask" or "park", and the reasons."""
    stop, ask = [], []
    if idea["simpler"]:
        stop.append(f"simpler: {idea['simpler']}")
    if idea["no_undo"]:
        stop.append("one mistake is too expensive and the model would decide")
    if idea["data"] == "none":
        stop.append("the data was never written down")
    elif idea["data"] is None:
        ask.append("data: where is it?")
    days = idea["access_days"]
    if days is not None and days > MAX_ACCESS_DAYS:
        stop.append(f"data: access takes about {days} days")
    elif days is None:
        ask.append("data: who gives the access, and when?")
    cost = hours(idea)
    if cost is None:
        ask.append("pain: how many, and how long does each take?")
    elif cost < MIN_HOURS:
        stop.append(f"pain: only {cost:.0f} hours a week")
    if idea["target"] is None:
        ask.append("number: how will both sides see that it worked?")
    if stop:
        return "park", stop
    return ("ask", ask) if ask else ("yes", [])


def main(path: str) -> None:
    ideas = json.loads(Path(path).read_text("utf-8"))
    order = {"yes": 0, "ask": 1, "park": 2}
    for idea in sorted(ideas, key=lambda i: (order[judge(i)[0]], -(hours(i) or 0))):
        verdict, reasons = judge(idea)
        cost = hours(idea)
        pain = "?" if cost is None else f"{cost:.0f}"
        print(f"{verdict:5}{idea['name']}  ({pain} hours a week)")
        for reason in reasons:
            print(f"       - {reason}")
        if verdict != "yes" and idea.get("reshape"):
            print(f"       > instead: {idea['reshape']}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
