"""Reference solution: read everything, compare hashes, embed the difference, apply once."""
import hashlib

from company import RateLimited


class ShrinkError(Exception):
    """The source suddenly lists far fewer documents. A person must look first."""


def _page(source, cursor, sleep, tries: int = 5) -> dict:
    for attempt in range(1, tries + 1):
        try:
            return source.list_page(cursor)
        except RateLimited as error:
            if attempt == tries:
                raise
            sleep(error.retry_after)


def _read_all(source, sleep) -> dict[str, dict]:
    documents, cursor = {}, None
    while True:
        page = _page(source, cursor, sleep)
        documents |= {d["id"]: d for d in page["documents"]}
        cursor = page["next"]
        if cursor is None:
            return documents


def _embed(texts: dict[str, str], embedder, size: int = 64) -> dict[str, str]:
    """hash -> vector. Each different text is paid for once."""
    hashes, vectors = list(texts), {}
    for start in range(0, len(hashes), size):
        part = hashes[start:start + size]
        vectors |= zip(part, embedder.embed([texts[h] for h in part]), strict=True)
    return vectors


def sync(source, embedder, store, sleep, max_shrink: float = 0.2) -> dict:
    documents = _read_all(source, sleep)
    old = store.rows
    deletes = [doc_id for doc_id in old if doc_id not in documents]
    if len(deletes) > max_shrink * len(old):
        raise ShrinkError(f"{len(deletes)} of {len(old)} documents are gone")

    known = {row["hash"]: row["vector"] for row in old.values()}  # a renamed file is not new text
    hashes, missing, changed = {}, {}, []
    regrouped = 0
    for doc_id, document in documents.items():
        digest = hashes[doc_id] = hashlib.sha256(document["text"].encode("utf-8")).hexdigest()
        row = old.get(doc_id)
        same_text = row is not None and row["hash"] == digest
        if same_text and sorted(row["groups"]) == sorted(document["groups"]):
            continue
        changed.append(doc_id)
        regrouped += same_text
        if digest not in known:
            missing[digest] = document["text"]

    vectors = known | _embed(missing, embedder)
    upserts = {i: {"hash": hashes[i], "groups": documents[i]["groups"], "vector": vectors[hashes[i]]}
               for i in changed}
    if upserts or deletes:
        store.apply(upserts, deletes)
    return {"embedded": len(missing), "regrouped": regrouped, "deleted": len(deletes)}
