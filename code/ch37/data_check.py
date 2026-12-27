"""First look at an export, on the day you get it. Usage: python data_check.py tickets.csv

Expects the columns id, opened, closed, category, question, solution.
"""

import csv
import re
import sys
from collections import Counter
from datetime import datetime
from statistics import median

NEEDED = ("id", "opened", "closed", "category", "question", "solution")
EMPTY = {"", "-", "n/a", "na", "done", "ok", "solved", "fixed", "resolved"}


def words(text: str) -> str:
    return " ".join(re.findall(r"[\w\u0980-\u09ff]+", text.lower()))


def look(rows: list[dict]) -> dict:
    missing = [name for name in NEEDED if rows and name not in rows[0]]
    if not rows or missing:
        raise ValueError(f"no rows, or columns missing: {missing}")
    opened = [datetime.fromisoformat(row["opened"]) for row in rows]
    weeks = max((max(opened) - min(opened)).days / 7, 1)
    waits = [
        (datetime.fromisoformat(row["closed"]) - start).total_seconds() / 3600
        for row, start in zip(rows, opened)
        if row["closed"]
    ]
    ids = Counter(row["id"] for row in rows)
    useful = [r for r in rows if words(r["solution"]) not in EMPTY]
    top = Counter(row["category"] or "(empty)" for row in rows).most_common(5)
    return {
        "rows": len(rows),
        "from_to": f"{min(opened):%Y-%m-%d} {max(opened):%Y-%m-%d}",
        "per_week": round(len(ids) / weeks),
        "same_id_twice": len(rows) - len(ids),
        "never_closed": sum(not row["closed"] for row in rows),
        "closed_before_opened": sum(wait < 0 for wait in waits),
        "median_hours": round(median(waits), 1) if waits else None,
        "real_solution": f"{len(useful) / len(rows):.0%}",
        "top": ", ".join(f"{name} {n / len(rows):.0%}" for name, n in top),
    }


def main(path: str) -> None:
    # utf-8-sig: Excel puts an invisible mark at the start of the file
    with open(path, encoding="utf-8-sig", newline="") as file:
        for name, value in look(list(csv.DictReader(file))).items():
            print(f"{name:22}{value}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
