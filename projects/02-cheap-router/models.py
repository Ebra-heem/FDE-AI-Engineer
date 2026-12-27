"""Two stand-in models. They replay saved replies, so no API key is needed."""
import json
from pathlib import Path


class RateLimited(Exception):
    """Too many requests: wait `retry_after` seconds, then the same call may work."""

    def __init__(self, retry_after: float):
        super().__init__(f"rate limited, retry after {retry_after} s")
        self.retry_after = retry_after


class OutOfCredit(Exception):
    """No money left. Waiting does not help."""


class FakeModel:
    """model(text) returns (label, confidence) and costs `cost` units per answered call."""

    def __init__(self, name: str, cost: int, busy_every: int = 0):
        self.name, self.cost, self.busy_every = name, cost, busy_every
        self.tries = self.answered = 0
        path = Path(__file__).parent / "data/replies.json"
        self._replies = json.loads(path.read_text(encoding="utf-8"))

    def __call__(self, text: str) -> tuple[str, float]:
        self.tries += 1
        if self.busy_every and self.tries % self.busy_every == 0:
            raise RateLimited(retry_after=2.0)
        self.answered += 1
        label, confidence = self._replies[" ".join(text.lower().split())][self.name]
        return label, confidence

    @property
    def spent(self) -> int:
        return self.answered * self.cost
