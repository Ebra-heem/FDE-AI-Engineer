"""Compare ways of splitting the same three documents, with the same questions.

Usage: python compare.py samples questions.jsonl
A question counts as found when one chunk in the top 3 holds everything it needs.
"""
import json
import sys
from pathlib import Path

from chunker import make_chunks
from clean import normalize
from embedder import from_environment
from readers import read

FILES = {"rules.docx": "একাডেমিক বিধিমালা ২০২৬", "library.pdf": "Library Rules 2026",
         "fees.xlsx": "Nabadiganta University: fees for 2026"}
K = 3


def fixed(parts: list, size: int) -> list[str]:
    """The method to avoid: cut every `size` characters, wherever that falls."""
    text = " ".join(part.text for part in parts)
    return [text[start:start + size] for start in range(0, len(text), size)]


def structured(parts: list, name: str, **options) -> list[str]:
    return [chunk.text for chunk in make_chunks(parts, name, FILES[name], **options)]


WAYS = {
    "whole document": lambda parts, name: fixed(parts, 10**9),
    "fixed 150 characters": lambda parts, name: fixed(parts, 150),
    "fixed 600 characters": lambda parts, name: fixed(parts, 600),
    "clause, no heading": lambda parts, name: structured(parts, name, prefix=False),
    "clause + heading": lambda parts, name: structured(parts, name),
    "merged to 350 + heading": lambda parts, name: structured(parts, name, target=350),
    "merged to 700 + heading": lambda parts, name: structured(parts, name, target=700),
}


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    embedder = from_environment()
    contents = {name: read(Path(argv[1]) / name).parts for name in FILES}
    cases = [json.loads(line) for line in open(argv[2], encoding="utf-8")]
    asked = embedder.embed([case["question"] for case in cases])
    print(f"{'way of splitting':<25} {'chunks':>6} {'intact':>6} {'top 1':>6} {'top 3':>6} {'sent':>6}")
    for way, split in WAYS.items():
        chunks = [normalize(text) for name, parts in contents.items() for text in split(parts, name)]
        order = (-(asked @ embedder.embed(chunks).T)).argsort(axis=1)[:, :K]
        good = [[all(normalize(need) in chunk for need in case["needs"]) for chunk in chunks]
                for case in cases]
        intact = sum(map(any, good))
        first = sum(row[ids[0]] for row, ids in zip(good, order))
        top = sum(any(row[i] for i in ids) for row, ids in zip(good, order))
        sent = sum(len(chunks[i]) for ids in order for i in ids) / len(cases)
        print(f"{way:<25} {len(chunks):>6} {intact:>6} {first:>6} {top:>6} {sent:>6.0f}")
    print(f"\n{len(cases)} questions. intact: some chunk holds the full answer."
          " sent: characters given to the model.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
