"""Two keyword lanes: exact codes, and BM25 for ordinary words."""
import math
from collections import Counter
from typing import Callable

from words import codes, words


def code_lane(question: str, texts: list[str]) -> list[int]:
    """Positions of the texts that contain a code from the question, as a whole word."""
    wanted = set(codes(question))
    return [n for n, text in enumerate(texts) if wanted & set(words(text))] if wanted else []


class BM25:
    """The standard keyword score, written out so that you can see how it works."""

    def __init__(self, texts: list[str], cut: Callable[[str], list[str]] = words,
                 k1: float = 1.5, b: float = 0.75):
        self.cut, self.k1, self.b = cut, k1, b
        self.counts = [Counter(cut(text)) for text in texts]
        self.lengths = [sum(count.values()) for count in self.counts]
        self.average = sum(self.lengths) / max(1, len(texts)) or 1
        found_in = Counter(word for count in self.counts for word in count)
        self.weight = {word: math.log(1 + (len(texts) - n + 0.5) / (n + 0.5))
                       for word, n in found_in.items()}  # rare words weigh more

    def score(self, question: str, number: int) -> float:
        count, total = self.counts[number], 0.0
        size = 1 - self.b + self.b * self.lengths[number] / self.average
        for word in self.cut(question):
            times = count[word]  # a second mention adds less than the first
            total += self.weight.get(word, 0) * times * (self.k1 + 1) / (times + self.k1 * size)
        return total

    def search(self, question: str, k: int) -> list[int]:
        """Positions of the best texts. A text without any shared word is left out."""
        scores = [(self.score(question, n), n) for n in range(len(self.counts))]
        return [n for score, n in sorted(scores, key=lambda s: (-s[0], s[1]))[:k] if score > 0]
