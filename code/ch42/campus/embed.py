"""Texts to unit vectors. EMBED_MODEL is a name or a folder, default LaBSE (768)."""

import os
from functools import lru_cache

import numpy as np


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer  # slow, so only when needed

    return SentenceTransformer(
        os.environ.get("EMBED_MODEL", "sentence-transformers/LaBSE")
    )


def embed(texts: list[str]) -> np.ndarray:
    return _model().encode(texts, normalize_embeddings=True, show_progress_bar=False)
