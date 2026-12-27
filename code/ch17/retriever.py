"""Wide search first, careful ordering second."""
from typing import Protocol

import numpy as np

from fuse import lead_with, rrf
from keyword_search import BM25, code_lane
from words import trigrams


class Reranker(Protocol):
    def order(self, question: str, texts: dict[str, str]) -> list[str]: ...


class Retriever:
    def __init__(self, items: list[dict], embedder, reranker: Reranker | None = None):
        self.ids = [item["id"] for item in items]
        self.texts = [item["text"] for item in items]
        self.embedder, self.reranker = embedder, reranker
        self.vectors = embedder.embed(self.texts)
        self.bm25 = BM25(self.texts, trigrams)

    def by_vector(self, question: str, k: int) -> list[int]:
        scores = self.vectors @ self.embedder.embed([question])[0]
        return [int(n) for n in np.argsort(-scores)[:k]]

    def candidates(self, question: str, wide: int = 12) -> list[int]:
        merged = rrf([self.by_vector(question, wide), self.bm25.search(question, wide)])
        return lead_with(code_lane(question, self.texts)[:wide], merged)[:wide]

    def search(self, question: str, k: int = 4, wide: int = 12) -> list[str]:
        found = {self.ids[n]: self.texts[n] for n in self.candidates(question, wide)}
        order = self.reranker.order(question, found) if self.reranker else list(found)
        return order[:k]
