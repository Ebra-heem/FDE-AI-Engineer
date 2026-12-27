"""Keep an answer and give it again, but only to someone who may see it."""

import hashlib
import json
import re
import unicodedata

import redis


def tidy(text: str) -> str:
    """Differences that do not change the question: case, spaces, last mark, digits."""
    text = unicodedata.normalize("NFC", text).lower()
    text = "".join(str(unicodedata.digit(c)) if c.isdecimal() else c for c in text)
    return " ".join(text.split()).rstrip("?!.। ")


def cache_key(question: str, **depends_on) -> str:
    """Everything that could change the answer must be named in `depends_on`."""
    parts = {"question": tidy(question), **depends_on}
    text = json.dumps(parts, sort_keys=True, ensure_ascii=False)
    return "answer:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


MINE = re.compile(
    r"\d{5,}|[a-z]{2,}-?\d{3,}|\b(my|me|mine|i|amar|ami|amake)\b|আমার|আমি|আমাকে"
)


def public(question: str) -> bool:
    """False for anything that looks like one person's own business."""
    return not MINE.search(tidy(question))


class Cache:
    def __init__(self, client: redis.Redis, seconds: int):
        self.redis, self.seconds = client, seconds

    def get(self, key: str) -> str | None:
        return self.redis.get(key)

    def put(self, key: str, answer: str) -> None:
        self.redis.set(key, answer, ex=self.seconds)
