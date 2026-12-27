"""Reference solution: an inverted index with BM25, permissions checked before ranking."""
import math
import re
import unicodedata
from collections import Counter, defaultdict

K1, B = 1.5, 0.75
MIN_COVERAGE = 0.5  # chosen on the "tune" questions only
SUFFIXES = ("গুলোর", "গুলো", "দের", "য়ের", "তে", "কে", "ের", "টি", "টা", "রা", "ে", "র")
STOP = set("কি কী কত কখন কোন কোথায় কোথা কার কীভাবে থেকে করলে করতে চাইলে করব হবে হয় যায় যাবে লাগে "
           "আছে দিনে দিন পাব নেব দেয় দেওয়া এবং ও না করা হতে হলে সঙ্গে জন্য the is of a to".split())


def words(text: str) -> list[str]:
    """Bangla and English words. \\w alone would cut Bangla words at their vowel signs."""
    text = unicodedata.normalize("NFC", text).lower()
    found = re.findall(r"[a-z]+|[0-9০-৯]+|[\u0980-\u09e5\u09f0-\u09ff\u200c\u200d]+", text)
    return [stem(word) for word in found if word not in STOP]


STOP = {unicodedata.normalize("NFC", word) for word in STOP}


def stem(word: str) -> str:
    for suffix in SUFFIXES:
        suffix = unicodedata.normalize("NFC", suffix)
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word


class Index:
    def __init__(self, documents: list[dict]):
        self._text = {d["id"]: d["text"] for d in documents}
        self._groups = {d["id"]: frozenset(d["groups"]) for d in documents}
        self._length: dict[str, int] = {}
        self._postings: dict[str, list[tuple[str, int]]] = defaultdict(list)
        for document in documents:
            found = words(document["text"])
            self._length[document["id"]] = len(found)
            for word, times in Counter(found).items():
                self._postings[word].append((document["id"], times))
        self._average = sum(self._length.values()) / max(len(documents), 1) or 1

    def _idf(self, word: str) -> float:
        df = len(self._postings.get(word, ()))
        return math.log(1 + (len(self._text) - df + 0.5) / (df + 0.5))

    def search(self, question: str, groups: list[str], k: int = 3) -> list[str]:
        allowed, scores = set(groups), defaultdict(float)
        for word in set(words(question)):
            idf = self._idf(word)
            for doc_id, times in self._postings.get(word, ()):  # only documents with this word
                if allowed.isdisjoint(self._groups[doc_id]):
                    continue
                norm = K1 * (1 - B + B * self._length[doc_id] / self._average)
                scores[doc_id] += idf * times * (K1 + 1) / (times + norm)
        return sorted(scores, key=lambda doc_id: (-scores[doc_id], doc_id))[:k]

    def _coverage(self, question: str, text: str) -> float:
        """The share of the question's weight that this text contains."""
        asked, present = set(words(question)), set(words(text))
        total = sum(self._idf(word) for word in asked)
        return sum(self._idf(word) for word in asked & present) / total if total else 0.0

    def answer(self, question: str, groups: list[str]) -> dict:
        best = self.search(question, groups, k=1)
        if not best or self._coverage(question, self._text[best[0]]) < MIN_COVERAGE:
            return {"status": "not_found"}
        title, *rules = re.findall(r"[^।]+।?", self._text[best[0]])
        sentences = [s.strip() for s in rules if s.strip()] or [title]
        quote = max(sentences, key=lambda s: self._coverage(question, s))
        return {"status": "found", "source": best[0], "quote": quote}
