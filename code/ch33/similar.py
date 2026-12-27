"""Would "similar enough" be safe as a cache key? Uses embedder.py from chapter 14.

Usage: PYTHONPATH=../ch14 python similar.py
"""

import json
from pathlib import Path

from embedder import from_environment

rows = [json.loads(x) for x in Path("pairs.jsonl").read_text("utf-8").splitlines()]
model = from_environment()
a, b = model.embed([r["a"] for r in rows]), model.embed([r["b"] for r in rows])
for row, score in sorted(zip(rows, (a * b).sum(axis=1)), key=lambda x: -x[1]):
    mark = "same     " if row["same"] else "DIFFERENT"
    print(f"{score:.2f} {mark} {row['a']}  /  {row['b']}")
