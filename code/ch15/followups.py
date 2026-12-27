"""How much does rewriting a follow-up help the search? Rewrites here are by hand."""
import sys

from campus import read_jsonl
from embedder import from_environment
from store import connect, search


def main() -> int:
    embedder, cases = from_environment(), read_jsonl("followups.jsonl")
    ways = {"last message only": lambda c: c["message"],
            "previous + last message": lambda c: f"{c['before']} {c['message']}",
            "rewritten question": lambda c: c["rewritten"]}
    print(f"{'search with':<26} {'top 1':>5} {'top 4':>5}   (of {len(cases)})")
    with connect() as db:
        for name, query in ways.items():
            found = [[h.id for h in search(db, query(c), embedder, k=4)] for c in cases]
            first = sum(ids[0] in c["answers"] for ids, c in zip(found, cases))
            top4 = sum(bool(set(ids) & set(c["answers"])) for ids, c in zip(found, cases))
            print(f"{name:<26} {first:>5} {top4:>5}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
