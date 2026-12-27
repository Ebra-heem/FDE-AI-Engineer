"""Compare reading every document with your index on an archive of 30,000 circulars."""
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import pick  # noqa: E402

work = pick.load(HERE)
from make_data import filler  # noqa: E402
from test_p04 import DOCUMENTS, WITH_ANSWER  # noqa: E402


def scan(documents, question, groups, k=3):
    """Count shared words in every document, for every question, then drop the forbidden ones."""
    asked = set(question.lower().split())
    ranked = sorted(documents, key=lambda d: -len(asked & set(d["text"].lower().split())))
    return [d["id"] for d in ranked[:k] if set(d["groups"]) & set(groups)]


def main():
    documents = list(DOCUMENTS.values()) + filler(30_000)
    started = time.perf_counter()
    index = work.Index(documents)
    print(f"building the index once: {time.perf_counter() - started:.2f} s")
    print(f"{'':12}{'in top 3':>9}{'ms per question':>17}")
    for name, search in [("read all", lambda q, g: scan(documents, q, g)), ("your index", index.search)]:
        started = time.perf_counter()
        hits = sum(q["answer_in"] in search(q["question"], q["groups"]) for q in WITH_ANSWER)
        each = (time.perf_counter() - started) / len(WITH_ANSWER) * 1000
        print(f"{name:12}{hits:5}/{len(WITH_ANSWER)}{each:17.2f}")


if __name__ == "__main__":
    main()
