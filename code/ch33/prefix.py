"""The same words, rules first or question first. Usage: python prefix.py

Shows the time only where the server runs one request at a time, as a local one does.
With a hosted API, look at the cached tokens instead.
"""

import json
import time
from pathlib import Path

from model import chat

RULES = Path("rules.txt").read_text("utf-8") * 4  # long enough to feel
rows = [json.loads(x) for x in Path("route.jsonl").read_text("utf-8").splitlines()]
for order in ("rules first", "question first"):
    times = []
    for row in rows[:8]:
        parts = [RULES, row["question"]]
        if order == "question first":
            parts.reverse()
        started = time.monotonic()
        reply = chat("small", "Answer briefly.", "\n\n".join(parts), 1)
        times.append(round(time.monotonic() - started, 1))
    print(order, times, "tokens:", reply.input, "cached:", reply.cached)
