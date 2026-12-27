"""A small vector index in two files: vectors (.npy) and what they mean (.json)."""
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from embedder import Embedder


class WrongModel(RuntimeError):
    """The index and the question were embedded by different models."""


@dataclass(frozen=True)
class Hit:
    id: str
    score: float
    text: str


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class VectorIndex:
    def __init__(self, model: str, items: list[dict], vectors: np.ndarray):
        if len(items) != len(vectors):
            raise ValueError("items and vectors do not match")
        self.model, self.items, self.vectors = model, items, vectors

    @classmethod
    def build(cls, items: list[dict], embedder: Embedder,
              old: "VectorIndex | None" = None) -> tuple["VectorIndex", int]:
        """Embed new or changed texts only. Return the index and how many were embedded."""
        known = {}
        if old and old.model == embedder.name:
            known = {text_hash(item["text"]): vector
                     for item, vector in zip(old.items, old.vectors)}
        new = [item["text"] for item in items if text_hash(item["text"]) not in known]
        if new:
            known |= {text_hash(text): vector
                      for text, vector in zip(new, embedder.embed(new))}
        vectors = np.stack([known[text_hash(item["text"])] for item in items])
        return cls(embedder.name, items, vectors), len(new)

    def search(self, question: str, embedder: Embedder, k: int = 3) -> list[Hit]:
        if embedder.name != self.model:
            raise WrongModel(f"index uses {self.model}, question uses {embedder.name}")
        scores = self.vectors @ embedder.embed([question])[0]  # unit vectors: dot = cosine
        best = np.argsort(-scores)[:k]
        return [Hit(self.items[i]["id"], float(scores[i]), self.items[i]["text"]) for i in best]

    def save(self, path: Path) -> None:
        np.save(path.with_suffix(".npy"), self.vectors)
        path.with_suffix(".json").write_text(
            json.dumps({"model": self.model, "items": self.items}, ensure_ascii=False, indent=1),
            encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "VectorIndex":
        meta = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        vectors = np.load(path.with_suffix(".npy"), allow_pickle=False)
        return cls(meta["model"], meta["items"], vectors)
