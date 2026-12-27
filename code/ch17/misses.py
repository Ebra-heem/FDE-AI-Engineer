"""Show where the right passage stands before and after each step."""
import sys

from embedder import from_environment
from evaluate import read, right_ids
from rerank import LocalReranker
from retriever import Retriever


def rank(order: list[str], right: set[str]) -> str:
    return str(next((n for n, item in enumerate(order, 1) if item in right), "-"))


def main(argv: list[str]) -> int:
    items, judge = read(argv[1]), LocalReranker()
    retriever = Retriever(items, from_environment())
    print("vector  +BM25  reranked  question")
    for case in read(argv[2]):
        question, right = case["question"], right_ids(case, items)
        vector = [retriever.ids[n] for n in retriever.by_vector(question, len(items))]
        if not right or int(rank(vector, right)) <= 4:
            continue
        wide = retriever.candidates(question)
        texts = {retriever.ids[n]: retriever.texts[n] for n in wide}
        print(f"{rank(vector, right):>6} {rank(list(texts), right):>6}"
              f" {rank(judge.order(question, texts), right):>9}  {question}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
