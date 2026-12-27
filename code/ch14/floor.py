"""What does each minimum score cost? Try several on labelled questions."""
import sys

from campus import read_jsonl
from embedder import from_environment
from store import connect, search


def outcome(hits: list, answers: list[str], floor: float) -> str:
    kept = [hit.id for hit in hits if hit.score >= floor]
    if not answers:
        return "refused" if not kept else "noise"
    return "found" if set(kept) & set(answers) else "lost"


def main() -> int:
    embedder, cases = from_environment(), read_jsonl("questions.jsonl")
    with connect() as db:
        results = [(search(db, case["question"], embedder), case["answers"]) for case in cases]
    answerable = sum(bool(answers) for _, answers in results)
    print(f"floor  right passage in top 4 (of {answerable})"
          f"  empty result when no answer (of {len(results) - answerable})")
    for floor in (0.0, 0.30, 0.35, 0.40, 0.45, 0.50):
        outcomes = [outcome(hits, answers, floor) for hits, answers in results]
        print(f"{floor:.2f} {outcomes.count('found'):>20} {outcomes.count('refused'):>38}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
