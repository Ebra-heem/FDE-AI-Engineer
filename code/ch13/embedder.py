"""Turn texts into unit vectors, with a local model or an API.

Environment:
  EMBED_BACKEND  local (default) or api
  EMBED_MODEL    model name or folder; default sentence-transformers/LaBSE
  OPENAI_API_KEY, OPENAI_BASE_URL (api only)
"""
import os
from typing import Protocol

import numpy as np


class Embedder(Protocol):
    name: str

    def embed(self, texts: list[str]) -> np.ndarray: ...


def _checked(vectors, texts: list[str]) -> np.ndarray:
    """Make sure there is one usable unit vector for each text."""
    array = np.asarray(vectors, dtype=np.float32)
    if array.ndim != 2 or len(array) != len(texts):
        raise ValueError("expected one vector per text")
    lengths = np.linalg.norm(array, axis=1, keepdims=True)
    if not np.isfinite(array).all() or (lengths == 0).any():
        raise ValueError("unusable vector")
    return array / lengths


class LocalEmbedder:
    def __init__(self, model: str):
        from sentence_transformers import SentenceTransformer  # slow import, only if used
        self.name = os.path.basename(model.rstrip("/"))
        self._model = SentenceTransformer(model)

    def embed(self, texts: list[str]) -> np.ndarray:
        return _checked(self._model.encode(texts, batch_size=32), texts)


class ApiEmbedder:
    def __init__(self, model: str, client=None, batch_size: int = 100):
        import openai
        self.name, self.batch_size = model, batch_size
        self._client = client or openai.OpenAI(timeout=30)

    def embed(self, texts: list[str]) -> np.ndarray:
        vectors = []
        for start in range(0, len(texts), self.batch_size):
            batch = texts[start:start + self.batch_size]
            response = self._client.embeddings.create(model=self.name, input=batch)
            # index, not arrival order, says which text a vector belongs to
            vectors += [item.embedding for item in sorted(response.data, key=lambda d: d.index)]
        return _checked(vectors, texts)


def from_environment() -> Embedder:
    if os.environ.get("EMBED_BACKEND", "local") == "api":
        return ApiEmbedder(os.environ["EMBED_MODEL"])
    return LocalEmbedder(os.environ.get("EMBED_MODEL", "sentence-transformers/LaBSE"))
