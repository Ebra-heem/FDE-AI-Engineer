"""Project 2: label every message well, and call the expensive model as little as possible."""
from models import OutOfCredit, RateLimited


def choose_threshold(rows: list[dict], target: float) -> float | None:
    """Find the cheapest threshold on the tuning set.

    A row is {"small": label, "confidence": float, "large": label, "gold": label}.
    Rule: use the small answer when confidence >= threshold, otherwise the large answer.
    Return the lowest threshold whose accuracy is at least `target`. It is one of the
    confidences in rows, or float("inf") for "always ask the large model".
    Return None when no threshold reaches the target.
    """
    raise NotImplementedError


def classify_all(texts: list[str], small, large, threshold: float, sleep) -> list[str]:
    """Return one label for each text, in the same order.

    small(text) and large(text) return (label, confidence).
    RateLimited: call sleep(error.retry_after), then try again, at most 3 tries in total.
    Still limited after 3 tries: the label is "human".
    OutOfCredit: let it stop everything at once.
    """
    raise NotImplementedError
