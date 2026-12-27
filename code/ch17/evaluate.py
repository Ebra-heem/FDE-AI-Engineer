"""Add one improvement at a time and measure each.

Usage: python evaluate.py passages.jsonl questions.jsonl [--rerank]
A question names its right passages in "answers", or the words they must hold in "needs".
"""
import json
import sys
import time

from embedder import from_environment
from keyword_search import BM25
from rerank import LocalReranker
from retriever import Retriever
from words import fold, trigrams, words

WIDE = 12


def read(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def right_ids(case: dict, items: list[dict]) -> set[str]:
    if "answers" in case:
        return set(case["answers"])
    return {i["id"] for i in items if all(fold(need) in fold(i["text"]) for need in case["needs"])}


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        print(__doc__, file=sys.stderr)
        return 2
    items = read(argv[1])
    cases = [(c["question"], right_ids(c, items)) for c in read(argv[2])]
    cases = [(question, right) for question, right in cases if right]
    plain = Retriever(items, from_environment())
    by_word, by_piece = BM25(plain.texts, words), BM25(plain.texts, trigrams)

    def ids(numbers: list[int]) -> list[str]:
        return [plain.ids[n] for n in numbers]

    ways = {"vector": lambda q: ids(plain.by_vector(q, WIDE)),
            "BM25, whole words": lambda q: ids(by_word.search(q, WIDE)),
            "BM25, three letters": lambda q: ids(by_piece.search(q, WIDE)),
            "vector + BM25 (RRF)": lambda q: ids(plain.candidates(q, WIDE))}
    if "--rerank" in argv:
        judge = LocalReranker()
        ways["vector, reranked"] = lambda q: judge.order(
            q, {plain.ids[n]: plain.texts[n] for n in plain.by_vector(q, WIDE)})
        ways["vector + BM25, reranked"] = lambda q: judge.order(
            q, {plain.ids[n]: plain.texts[n] for n in plain.candidates(q, WIDE)})
    print(f"{'search':<24} {'top 1':>5} {'top 4':>5} {f'top {WIDE}':>6} {'seconds':>8}"
          f"   (of {len(cases)})")
    for name, search in ways.items():
        started = time.perf_counter()
        found = [search(question) for question, _ in cases]
        seconds = (time.perf_counter() - started) / len(cases)
        hits = [sum(bool(set(row[:k]) & right) for row, (_, right) in zip(found, cases))
                for k in (1, 4, WIDE)]
        print(f"{name:<24} {hits[0]:>5} {hits[1]:>5} {hits[2]:>6} {seconds:>8.2f}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
