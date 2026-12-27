"""Try the router on labelled questions. Usage: python run_router.py"""

import json
from pathlib import Path

from model import chat
from router import pick

rows = [json.loads(x) for x in Path("route.jsonl").read_text("utf-8").splitlines()]
tokens = []


def ask(*args):
    reply = chat(*args)
    tokens.append((reply.input, reply.output))
    return reply


for row in rows:
    went = pick(row["question"], ask)
    right = (went == "small") == (row["level"] == "easy")
    print(row["id"], row["level"], went, "" if right else "<--", row["question"])
print("average tokens in, out:", [round(sum(t) / len(t)) for t in zip(*tokens)])
