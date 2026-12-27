"""Build the handbook index, or search it.

Usage:
  python search.py build handbook.jsonl
  python search.py ask "When does the library close?"
"""
import json
import sys
from pathlib import Path

from embedder import from_environment
from vector_index import VectorIndex

INDEX = Path("index")


def read_jsonl(path: str) -> list[dict]:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[1] not in ("build", "ask"):
        print(__doc__, file=sys.stderr)
        return 2
    embedder = from_environment()
    if argv[1] == "build":
        old = VectorIndex.load(INDEX) if INDEX.with_suffix(".json").exists() else None
        index, embedded = VectorIndex.build(read_jsonl(argv[2]), embedder, old)
        index.save(INDEX)
        print(f"{len(index.items)} paragraphs, {embedded} embedded, "
              f"{index.vectors.shape[1]} numbers each, model {index.model}")
        return 0
    for hit in VectorIndex.load(INDEX).search(argv[2], embedder):
        print(f"{hit.score:.2f} {hit.id} {hit.text}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
