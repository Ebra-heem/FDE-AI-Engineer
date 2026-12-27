"""Measure search quality on labelled questions, against a keyword baseline.

Usage: python evaluate.py questions.jsonl     (after: python search.py build ...)
"""
import re
import sys

from embedder import from_environment
from search import INDEX, read_jsonl
from vector_index import VectorIndex

KINDS = {"bn": "Bangla", "en": "English", "bl": "Banglish"}
WORD = re.compile(r"[\w\u0980-\u09FF]+")


def words(text: str) -> set[str]:
    return set(WORD.findall(text.lower()))


def keyword_top(items: list[dict], question: str) -> str | None:
    """The paragraph with the most shared words, or None when nothing is shared."""
    scored = [(len(words(item["text"]) & words(question)), item["id"]) for item in items]
    best = max(score for score, _ in scored)
    return next(i for score, i in scored if score == best) if best else None


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: python evaluate.py <questions.jsonl>", file=sys.stderr)
        return 2
    embedder, index = from_environment(), VectorIndex.load(INDEX)
    rows = []
    for case in read_jsonl(argv[1]):
        hits = index.search(case["question"], embedder)
        rows.append({**case, "hits": [hit.id for hit in hits], "top": hits[0].score,
                     "keyword": keyword_top(index.items, case["question"])})

    print(f"{'questions':<10} {'n':>2} {'keyword@1':>10} {'vector@1':>9} {'vector@3':>9}")
    for kind, name in KINDS.items():
        group = [row for row in rows if row["kind"] == kind]
        print(f"{name:<10} {len(group):>2}"
              f" {sum(row['keyword'] in row['answers'] for row in group):>10}"
              f" {sum(row['hits'][0] in row['answers'] for row in group):>9}"
              f" {sum(bool(set(row['hits']) & set(row['answers'])) for row in group):>9}")

    right = [row["top"] for row in rows if row["answers"] and row["hits"][0] in row["answers"]]
    wrong = [row["top"] for row in rows if row["answers"] and row["hits"][0] not in row["answers"]]
    none = [row["top"] for row in rows if not row["answers"]]
    print("\ntop score      lowest  highest")
    for name, scores in [("right", right), ("wrong", wrong), ("no answer", none)]:
        if scores:
            print(f"{name:<14} {min(scores):>6.2f} {max(scores):>8.2f}")
    print("\nmissed (right paragraph not in the top 3):")
    for row in rows:
        if row["answers"] and not set(row["hits"]) & set(row["answers"]):
            print(f"  {row['id']} {row['question']} -> {row['hits'][0]}, "
                  f"expected {row['answers'][0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
