"""One day in numbers, and a warning when a number is strange.

Usage: python report.py trace.jsonl
Exit codes: 0 = quiet, 1 = at least one warning
"""

import json
import math
import sys
from collections import Counter
from pathlib import Path

# (what, highest share that is still normal). Start wide, then learn from your own days
NORMAL = {"not_found": 0.20, "failed": 0.02, "blind": 0.05}
MIN_REQUESTS = 30  # 1 bad answer out of 3 is not an incident


def percentile(values: list[int], share: int) -> int:
    ordered = sorted(values)
    return ordered[math.ceil(len(ordered) * share / 100) - 1]


def read(path: str) -> tuple[list[dict], int]:
    """A cut-off last line must not stop the report."""
    lines, broken = [], 0
    for text in Path(path).read_text("utf-8").splitlines():
        try:
            lines.append(json.loads(text))
        except ValueError:
            broken += 1
    return lines, broken


def summary(lines: list[dict]) -> dict:
    step = {name: [x for x in lines if x["step"] == name] for name in STEPS}
    whole, calls = step["request"], step["model"]
    return {
        "requests": len(whole),
        "not_found": sum(x.get("outcome") == "not_found" for x in whole),
        "failed": sum("error" in x for x in whole),
        "blind": sum(x["found"][0][2] == 0 for x in step["search"]),
        "p50_ms": percentile([x["ms"] for x in whole], 50),
        "p95_ms": percentile([x["ms"] for x in whole], 95),
        "usd": round(sum(x.get("usd", 0) for x in calls), 6),
        "rules": Counter(
            x["found"][0][0] for x in step["search"] if x["found"][0][2]
        ),
        "versions": Counter((x["app"], x["prompt"]) for x in whole),
    }


def warnings(day: dict) -> list[str]:
    if day["requests"] < MIN_REQUESTS:
        return []
    found = []
    for name, normal in NORMAL.items():
        share = day[name] / day["requests"]
        if share > normal:
            found.append(f"{name}: {share:.0%}, normal is up to {normal:.0%}")
    return found


STEPS = ("request", "search", "model")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    lines, broken = read(sys.argv[1])
    if not any(x["step"] == "request" for x in lines):
        sys.exit("no requests in this file")  # a silent day is also a warning
    day = summary(lines)
    for name, value in day.items():
        if isinstance(value, Counter):
            value = ", ".join(f"{k} {n}" for k, n in value.most_common(5))
        print(f"{name:10} {value}")
    if broken:
        print(f"{broken} broken lines were skipped")
    problems = warnings(day)
    for problem in problems:
        print("WARNING", problem)
    sys.exit(bool(problems))
