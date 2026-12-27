"""Milestone 1: everything in one JSON file. No permissions, so only public documents."""

import json
from pathlib import Path

import numpy as np

from .embed import embed


def save(path: Path, pieces: list[tuple[str, str]]) -> None:
    vectors = embed([text for _, text in pieces])
    rows = [
        {
            "id": i,
            "file": file,
            "text": text,
            "vector": [round(float(x), 5) for x in v],
        }
        for i, ((file, text), v) in enumerate(zip(pieces, vectors), 1)
    ]
    path.write_text(json.dumps(rows, ensure_ascii=False), "utf-8")


def search(path: Path, question: str, top: int = 4) -> list[dict]:
    rows = json.loads(path.read_text("utf-8"))
    scores = np.array([row["vector"] for row in rows]) @ embed([question])[0]
    return [rows[i] for i in np.argsort(-scores)[:top]]
