"""Which complaints cannot wait for Wednesday? Reads complaints.jsonl, runs every hour.

A line: {"at": "2027-01-11T10:05", "topic": "vpn", "text": "..."}
"""

import json
import re
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

DANGER = re.compile(
    r"password.{0,40}(sent|shown|visible)|someone else'?s|leak|locked out|"
    r"অন্যের|দেখা যাচ্ছে|ফাঁস",
    re.IGNORECASE,
)
SAME, HOURS = 3, 24


def urgent(rows: list[dict]) -> list[tuple[str, str]]:
    out, recent = [], defaultdict(list)
    for row in sorted(rows, key=lambda r: r["at"]):
        at = datetime.fromisoformat(row["at"])
        if DANGER.search(row["text"]):
            out.append((row["topic"], f"danger: {row['text']}"))
        times = [t for t in recent[row["topic"]] if at - t <= timedelta(hours=HOURS)]
        recent[row["topic"]] = times + [at]
        if len(times) + 1 == SAME:
            out.append((row["topic"], f"{SAME} complaints in {HOURS} hours"))
    return out


if __name__ == "__main__":
    lines = Path("complaints.jsonl").read_text("utf-8").splitlines()
    for topic, why in urgent([json.loads(line) for line in lines]):
        print(f"{topic}: {why}")
