"""Look at the log of the last day. Usage: python watch.py drafts.jsonl [NOW]

Exit code 1 when a person must look. Run it every 15 minutes with cron.
"""

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

LEAST = 20  # below this many drafts a percentage says nothing
RULES = {  # name: (highest share, first step in docs/runbook.md)
    "model_error": (0.05, "step 2"),
    "tracking_down": (0.10, "step 3"),
    "held_back": (0.10, "step 4"),
    "no_draft": (0.35, "step 5"),
}


def alarms(rows: list[dict]) -> list[str]:
    asked = [r for r in rows if "status" in r]
    if len(asked) < LEAST:
        return []
    found = []
    for name, (most, step) in RULES.items():
        number = sum(r["status"] == name or r.get(name) is True for r in asked)
        if number / len(asked) > most:
            found.append(
                f"{name}: {number} of {len(asked)}, more than {most:.0%}: {step}"
            )
    judged = [r["did"] for r in rows if "did" in r]
    thrown = judged.count("threw_away")
    if len(judged) >= LEAST and thrown / len(judged) > 0.25:
        found.append(f"thrown away: {thrown} of {len(judged)}, more than 25%: step 5")
    return found


if __name__ == "__main__":
    now = datetime.now(timezone.utc)
    if len(sys.argv) == 3:
        now = datetime.fromisoformat(sys.argv[2])
    lines = Path(sys.argv[1]).read_text("utf-8").splitlines()
    rows = [json.loads(line) for line in lines]
    day = [
        r for r in rows if now - datetime.fromisoformat(r["at"]) < timedelta(days=1)
    ]
    if found := alarms(day):
        sys.exit("\n".join(found))
    print(f"{len(day)} lines, nothing to do")
