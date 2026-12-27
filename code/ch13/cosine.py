"""Cosine similarity by hand, with three-number toy vectors (not from a model)."""
import math


def cosine(u, v):
    if len(u) != len(v):
        raise ValueError("vectors have different lengths")
    dot = sum(p * q for p, q in zip(u, v))
    return dot / (math.hypot(*u) * math.hypot(*v))


if __name__ == "__main__":
    # invented axes: money, exam, library
    vectors = {
        "late fee":      [0.9, 0.1, 0.0],
        "fine for fees": [1.8, 0.3, 0.1],
        "exam hall":     [0.1, 0.9, 0.1],
        "borrow a book": [0.1, 0.0, 0.9],
    }
    for name, vector in vectors.items():
        print(f"{name:<14} {cosine(vectors['late fee'], vector):.2f}")
