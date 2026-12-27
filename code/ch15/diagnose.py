"""Find the stage that broke, working backwards from a wrong answer.

Usage: python diagnose.py "<question>" "<words that a right passage contains>" <source.jsonl>
"""
import sys

from campus import read_jsonl
from embedder import from_environment
from store import Hit, connect, search

ADVICE = {
    "generation": "The model had the fact. Look at the prompt, the model and the trace.",
    "retrieval": "The fact is stored but was not sent. Look at the rank, k and the wording.",
    "ingestion": "The source has the fact, the store does not. Look at the loader and its date.",
    "missing document": "Nobody gave us this fact. Ask the customer for the document.",
}


def diagnose(fact: str, ranked: list[Hit], source: list[str], k: int) -> tuple[str, int | None]:
    """ranked is the whole store, best first. Return the stage and the rank of the fact."""
    rank = next((n for n, hit in enumerate(ranked, 1) if fact in hit.body), None)
    if rank:
        return ("generation" if rank <= k else "retrieval"), rank
    return ("ingestion" if any(fact in text for text in source) else "missing document"), None


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(__doc__, file=sys.stderr)
        return 2
    question, fact = argv[1], argv[2]
    with connect() as db:
        ranked = search(db, question, from_environment(), k=1_000_000)
    stage, rank = diagnose(fact, ranked, [item["text"] for item in read_jsonl(argv[3])], k=4)
    print(f"stage: {stage}\nrank:  {rank or '-'} of {len(ranked)}\n{ADVICE[stage]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
