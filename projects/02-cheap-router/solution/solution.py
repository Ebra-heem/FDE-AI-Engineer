"""Reference solution: a sorted sweep for the threshold, then cache, small model, large model."""
from itertools import groupby

from models import RateLimited


def choose_threshold(rows: list[dict], target: float) -> float | None:
    if not rows:
        return None
    needed = target * len(rows) - 1e-9
    correct = sum(row["large"] == row["gold"] for row in rows)  # everything goes to the large model
    best = float("inf") if correct >= needed else None
    ordered = sorted(rows, key=lambda row: -row["confidence"])
    # Lower the threshold step by step; only the rows of that step change hands
    for confidence, group in groupby(ordered, key=lambda row: row["confidence"]):
        for row in group:
            correct += (row["small"] == row["gold"]) - (row["large"] == row["gold"])
        if correct >= needed:
            best = confidence
    return best


def _ask(model, text: str, sleep, tries: int = 3):
    """The model's reply, or None when it stays busy."""
    for attempt in range(1, tries + 1):
        try:
            return model(text)
        except RateLimited as error:
            if attempt < tries:
                sleep(error.retry_after)
    return None


def classify_all(texts: list[str], small, large, threshold: float, sleep) -> list[str]:
    known: dict[str, str] = {}
    labels = []
    for text in texts:
        key = " ".join(text.lower().split())
        if key not in known:
            reply = _ask(small, text, sleep)
            if reply is None or reply[1] < threshold:
                reply = _ask(large, text, sleep)
            if reply is None:
                labels.append("human")  # not saved: the next copy deserves a new try
                continue
            known[key] = reply[0]
        labels.append(known[key])
    return labels
