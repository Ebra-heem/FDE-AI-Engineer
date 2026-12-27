"""The customer's document system, the embedding service and our index, all in memory.

Do not change this file.
"""
import hashlib


class RateLimited(Exception):
    def __init__(self, retry_after: float):
        super().__init__(f"retry after {retry_after} s")
        self.retry_after = retry_after


class Source:
    """list_page(cursor) returns {"documents": [...], "next": cursor or None}, 100 at a time.

    A document is {"id", "text", "groups", "updated_at"}. Some editors save without
    touching updated_at, so it cannot be trusted. A deleted document is simply not listed.
    """

    def __init__(self, documents: list[dict], busy: int = 0, breaks_at_page: int | None = None):
        self.documents, self._busy, self._breaks = documents, busy, breaks_at_page
        self.calls = 0

    def list_page(self, cursor: int | None = None) -> dict:
        self.calls += 1
        if self._busy > 0:
            self._busy -= 1
            raise RateLimited(1.5)
        start = cursor or 0
        if self._breaks is not None and start // 100 >= self._breaks:
            raise ConnectionError("the document system went away")
        page = [dict(d, groups=list(d["groups"])) for d in self.documents[start:start + 100]]
        more = start + 100 < len(self.documents)
        return {"documents": page, "next": start + 100 if more else None}


class Embedder:
    """embed(texts) takes 1 to 64 texts. We pay per text, and each request takes time."""

    def __init__(self, breaks_at_request: int | None = None):
        self.texts = self.requests = 0
        self._breaks = breaks_at_request

    def embed(self, texts: list[str]) -> list[str]:
        if not 1 <= len(texts) <= 64:
            raise ValueError("send 1 to 64 texts")
        self.requests += 1
        if self.requests == self._breaks:
            raise ConnectionError("the embedding service went away")
        self.texts += len(texts)
        return ["v:" + hashlib.sha256(t.encode("utf-8")).hexdigest()[:8] for t in texts]


class Store:
    """The live index. rows: id -> {"hash", "groups", "vector"}.

    apply() changes everything in one transaction. Searches see the result at once.
    """

    def __init__(self):
        self.rows: dict[str, dict] = {}
        self.applied = 0

    def apply(self, upserts: dict[str, dict], deletes: list[str]) -> None:
        for row in upserts.values():
            if set(row) != {"hash", "groups", "vector"}:
                raise ValueError("a row needs hash, groups and vector")
        self.applied += 1
        self.rows = {i: r for i, r in (self.rows | upserts).items() if i not in set(deletes)}


def make_documents(count: int) -> list[dict]:
    return [{"id": f"D-{n:05d}", "groups": ["staff"] if n % 4 else ["public"],
             "text": f"নীতিমালা {n}: আবেদন {n % 30 + 1} দিনের মধ্যে জমা দিতে হবে।",
             "updated_at": "2026-12-01T00:00:00Z"} for n in range(count)]
