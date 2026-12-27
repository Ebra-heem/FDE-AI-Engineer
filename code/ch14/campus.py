"""Load the handbook into PostgreSQL, or search it.

Usage:
  python campus.py load handbook.jsonl
  python campus.py ask "When does the library close?" [department]
"""
import json
import sys
from pathlib import Path

from embedder import from_environment
from store import connect, search, sync


def read_jsonl(path: str) -> list[dict]:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def main(argv: list[str]) -> int:
    if len(argv) not in (3, 4) or argv[1] not in ("load", "ask"):
        print(__doc__, file=sys.stderr)
        return 2
    with connect() as db:
        if argv[1] == "load":
            print(sync(db, read_jsonl(argv[2]), from_environment()))
            return 0
        department = argv[3] if len(argv) == 4 else None
        for hit in search(db, argv[2], from_environment(), department=department):
            print(f"{hit.score:.2f} {hit.id} {hit.body}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
