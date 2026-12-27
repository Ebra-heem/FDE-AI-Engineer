"""Write the answer page for one saved reply.

Usage: python show.py ../ch14/handbook.jsonl replies.jsonl Q-14 answer.html
"""
import sys
from pathlib import Path

from campus import read_jsonl
from grounding import check
from page import render
from store import Hit


def main(argv: list[str]) -> int:
    if len(argv) != 5:
        print(__doc__, file=sys.stderr)
        return 2
    bodies = {item["id"]: item["text"] for item in read_jsonl(argv[1])}
    saved = {row["id"]: row for row in read_jsonl(argv[2])}
    if argv[3] not in saved:
        print(f"no reply for {argv[3]}", file=sys.stderr)
        return 1
    row = saved[argv[3]]
    hits = [Hit(i, 0.0, bodies[i]) for i in row["sent"]]
    result = check(row["reply"], row["question"], hits)
    Path(argv[4]).write_text(render(row["question"], result, hits), encoding="utf-8")
    print(result.status, *result.problems)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
