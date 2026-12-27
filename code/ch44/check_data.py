"""Look at the data before promising anything.

Usage: python check_data.py data/tracking_sample.csv 2026-12-01T09:00
"""

import csv
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

KNOWN = {
    "in transit", "delivered", "out for delivery",
    "waiting for the receiver", "returning to merchant",
}  # fmt: skip
STALE_HOURS = 72


def tracking(rows: list[dict], now: datetime) -> dict:
    count = Counter(rows=len(rows))
    for row in rows:
        count["bad number"] += not re.fullmatch(r"DJ-\d{6}", row["number"])
        count["unknown status"] += row["status"] not in KNOWN
        if not row["last_scan"]:
            count["no scan time"] += 1
        elif row["status"] != "delivered":
            count["still moving"] += 1
            age = now - datetime.fromisoformat(row["last_scan"])
            count["still moving, old scan"] += (
                age.total_seconds() > STALE_HOURS * 3600
            )
    count["same number twice"] = len(rows) - len({r["number"] for r in rows})
    return dict(count)


def policies(folder: Path) -> list[str]:
    """Files that a person must repair before the assistant may read them."""
    wrong = []
    for path in sorted(folder.glob("*.md")):
        text = path.read_text("utf-8")
        if not text.startswith("# ") or "\n## " not in text:
            wrong.append(f"{path.name}: no title or no section")
    return wrong


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8", newline="") as file:
        found = tracking(
            list(csv.DictReader(file)), datetime.fromisoformat(sys.argv[2])
        )
    for name, number in found.items():
        print(f"{name:24}{number:>5}")
    print(
        "policies to repair:",
        policies(Path(__file__).with_name("policies")) or "none",
    )
