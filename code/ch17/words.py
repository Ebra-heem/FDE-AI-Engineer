"""Cut text into searchable words, the same way for documents and questions."""
import re

from clean import normalize

DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
# letters and digits, with - / . _ allowed inside: PO-77140, 3.75, CSE-2203
WORD = re.compile(r"[\w\u0980-\u09ff\u200c\u200d]+(?:[-/._][\w\u0980-\u09ff\u200c\u200d]+)*")


def fold(text: str) -> str:
    """Differences that do not matter for a search: case, digits, two spellings of য়."""
    return normalize(text).translate(DIGITS).lower()


def words(text: str) -> list[str]:
    return WORD.findall(fold(text))


def trigrams(text: str) -> list[str]:
    """Pieces of three characters. পরীক্ষা and পরীক্ষার then share most of their pieces."""
    pieces = []
    for word in words(text):
        padded = f"_{word}_"
        pieces += [padded[i:i + 3] for i in range(max(1, len(padded) - 2))]
    return pieces


def codes(question: str) -> list[str]:
    """Order numbers, course codes and the like: letters and digits in one word."""
    return [word for word in words(question)
            if re.search(r"[a-z]", word) and re.search(r"\d", word)]
