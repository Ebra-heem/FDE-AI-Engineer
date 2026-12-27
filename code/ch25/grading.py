"""Apply the written rule to one answer, and say how sure a score can be."""

import math
import re
import unicodedata

DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def normalise(text: str) -> str:
    """Lower case, Latin digits, one space between words, no punctuation."""
    text = unicodedata.normalize("NFC", text).translate(DIGITS).lower()
    text = re.sub(r"(?<=\d),(?=\d)", "", text)  # 1,500 -> 1500
    text = re.sub(r"[^\w.\u0980-\u09ff]|\.(?!\d)", " ", text)
    return f" {' '.join(text.split())} "


def found(phrase: str, answer: str) -> bool:
    """`answer` is normalised. "=no" matches the whole word, "no" also "notice"."""
    whole = phrase.startswith("=")
    return normalise(phrase.lstrip("=")).rstrip() + " " * whole in answer


def missing(answer: str, must: list[list[str]], phrases: dict) -> list[str]:
    """Every group in `must` needs one of its phrases. Return the groups without."""
    text, failed = normalise(answer), []
    for group in must:
        options = [p for name in group for p in phrases.get(name, [name])]
        if not any(found(p, text) for p in options):
            failed.append(group[0])
    return failed


def interval(passed: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson 95% interval for a pass rate; still sensible at 5 out of 5."""
    rate, spread = passed / total, z * z / total
    centre = (rate + spread / 2) / (1 + spread)
    half = (
        z / (1 + spread) * math.sqrt(rate * (1 - rate) / total + spread / 4 / total)
    )
    return max(0.0, centre - half), min(1.0, centre + half)
