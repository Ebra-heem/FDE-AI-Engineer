"""Nightly job: read every source, build a new index, check it, then switch.

python sync.py run [--allow-shrink SOURCE]
python sync.py rollback
Environment: DATABASE_URL, COMPANY_DATA, and EMBED_MODEL for the embedder.
"""

import argparse
import hashlib
import json
import logging
import os
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector

from sources import Document, all_sources

log = logging.getLogger("sync")
LOCK = 240024  # any fixed number: only one sync may run at a time
MAX_SHRINK = 0.3
MAX_BAD = 0.05
KEEP_OLD = 3


def connect() -> psycopg.Connection:
    db = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True)
    db.execute(Path(__file__).with_name("schema.sql").read_text())
    register_vector(db)
    return db


def hash_of(*parts: str) -> str:
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def pieces(doc: Document) -> list[str]:
    """One piece for each paragraph, always with the title, as in chapter 16."""
    paragraphs = [p.strip() for p in doc.body.split("\n\n") if p.strip()]
    return [f"{doc.title}\n{paragraph}" for paragraph in paragraphs]


def fault(doc: Document) -> str | None:
    """Why this document must not go into the index, or None."""
    if len(doc.body.strip()) < 10:
        return "empty"
    if "\ufffd" in doc.body:
        return "broken characters"
    if not doc.acl or "" in doc.acl:
        return "no reader group"
    return None


def collect(source, before: int, may_shrink: bool) -> tuple[list[Document], dict]:
    """Read one source and decide whether the result can be trusted."""
    good, bad, problems = {}, {}, []
    try:
        for doc in source.read():
            reason = "duplicate id" if doc.id in good else fault(doc)
            if reason:
                bad[doc.id] = reason
            else:
                good[doc.id] = doc
        as_of = source.as_of()
    except Exception as err:  # any failure of one source must stop the switch
        log.exception("source %s failed", source.name)
        return [], {"problems": [f"could not be read: {type(err).__name__}: {err}"]}
    if not good:
        problems.append("no documents at all")
    elif len(good) < before * (1 - MAX_SHRINK) and not may_shrink:
        problems.append(f"shrank from {before} to {len(good)} documents")
    if len(bad) > max(1, MAX_BAD * (len(good) + len(bad))):
        problems.append(f"{len(bad)} unusable documents")
    if as_of and source.max_age_hours:
        age = (datetime.now(timezone.utc) - as_of).total_seconds() / 3600
        if age > source.max_age_hours:
            problems.append(f"the export is {age:.0f} hours old")
    report = {"documents": len(good), "left_out": bad, "problems": problems}
    return list(good.values()), report


def embed_missing(db, embedder, texts: list[str]) -> int:
    """Embed only texts that were never seen before. Returns how many."""
    wanted = {hash_of(text): text for text in texts}
    known = db.execute(
        "UPDATE vectors SET used_at = now() WHERE model = %s AND body_hash = ANY(%s)"
        " RETURNING body_hash",
        (embedder.name, list(wanted)),
    ).fetchall()
    for (body_hash,) in known:
        del wanted[body_hash]
    if wanted:
        vectors = embedder.embed(list(wanted.values()))
        with db.transaction(), db.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO vectors (model, body_hash, embedding) VALUES (%s, %s, %s)",
                [(embedder.name, h, v) for h, v in zip(wanted, vectors, strict=True)],
            )
    return len(wanted)


def live_documents(db) -> dict[tuple[str, str], tuple[str, tuple[str, ...]]]:
    rows = db.execute(
        "SELECT source, doc_id, string_agg(body, E'\\n' ORDER BY part), min(acl)"
        " FROM live_chunks GROUP BY source, doc_id"
    )
    return {(s, d): (hash_of(body), tuple(acl)) for s, d, body, acl in rows}


def compare(old: dict, new: dict) -> dict:
    """What changed since the live build. For people to read, not for the logic."""
    both = old.keys() & new.keys()
    return {
        "new": len(new.keys() - old.keys()),
        "deleted": sorted("/".join(key) for key in old.keys() - new.keys()),
        "text_changed": sum(old[key][0] != new[key][0] for key in both),
        "access_changed": sorted(
            "/".join(key) for key in both if old[key][1] != new[key][1]
        ),
    }


def apply_access(db, healthy: list[str], old: dict, new: dict) -> list[str]:
    """Bring deletions and access changes of healthy sources into the live build."""
    changed = []
    for key, (_, acl) in old.items():
        if key[0] not in healthy or (key in new and new[key][1] == acl):
            continue
        where = (
            " WHERE source = %s AND doc_id = %s"
            " AND build_id = (SELECT id FROM builds WHERE status = 'live')"
        )
        if key in new:
            db.execute(
                "UPDATE chunks SET acl = %s" + where, (list(new[key][1]), *key)
            )
        else:
            db.execute("DELETE FROM chunks" + where, key)
        changed.append("/".join(key))
    return sorted(changed)


def run(db, sources, embedder, allow_shrink=()) -> dict:
    if not db.execute("SELECT pg_try_advisory_lock(%s)", (LOCK,)).fetchone()[0]:
        raise RuntimeError("another sync is still running")
    try:
        return _run(db, sources, embedder, allow_shrink)
    finally:
        db.execute("SELECT pg_advisory_unlock(%s)", (LOCK,))


def _run(db, sources, embedder, allow_shrink) -> dict:
    build = db.execute("INSERT INTO builds DEFAULT VALUES RETURNING id").fetchone()[0]
    old = live_documents(db)
    before = Counter(source for source, _ in old)
    report = {"build": build, "sources": {}}
    rows, new = [], {}
    for source in sources:
        docs, found = collect(
            source, before[source.name], source.name in allow_shrink
        )
        report["sources"][source.name] = found
        for doc in docs:
            parts = pieces(doc)
            acl = tuple(sorted(doc.acl))
            new[source.name, doc.id] = (hash_of("\n".join(parts)), acl)
            rows += [(source.name, doc.id, n, acl, t) for n, t in enumerate(parts)]
    healthy = [n for n, found in report["sources"].items() if not found["problems"]]
    if len(healthy) < len(sources):
        # the texts can wait for tomorrow, but a document made private today cannot
        report["access_applied"] = apply_access(db, healthy, old, new)
        return finish(db, build, "rejected", report)
    report["embedded"] = embed_missing(db, embedder, [row[4] for row in rows])
    report["pieces"], report["changes"] = len(rows), compare(old, new)
    with db.transaction():
        with db.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO chunks"
                " (build_id, source, doc_id, part, acl, body, embedding)"
                " SELECT %s, %s, %s, %s, %s, %s, embedding FROM vectors"
                " WHERE model = %s AND body_hash = %s",
                [
                    (build, s, d, n, list(acl), text, embedder.name, hash_of(text))
                    for s, d, n, acl, text in rows
                ],
            )
        stored = db.execute(
            "SELECT count(*) FROM chunks WHERE build_id = %s", (build,)
        ).fetchone()[0]
        if stored != len(rows):
            raise RuntimeError(f"stored {stored} of {len(rows)} pieces")
        # readers see the old build until this transaction ends, then only the new one
        db.execute("UPDATE builds SET status = 'old' WHERE status = 'live'")
        return finish(db, build, "live", report)


def finish(db, build: int, status: str, report: dict) -> dict:
    report["status"] = status
    db.execute(
        "UPDATE builds SET status = %s, finished_at = clock_timestamp(), report = %s"
        " WHERE id = %s",
        (status, json.dumps(report, ensure_ascii=False), build),
    )
    db.execute(
        "DELETE FROM chunks WHERE build_id IN (SELECT id FROM builds"
        " WHERE status = 'old' ORDER BY id DESC OFFSET %s)",
        (KEEP_OLD,),
    )
    return report


def rollback(db) -> int:
    """Make the previous build live again, but with the newest permissions we know."""
    with db.transaction():
        found = db.execute(
            "SELECT id FROM builds WHERE status = 'old' AND EXISTS"
            " (SELECT FROM chunks WHERE build_id = builds.id) ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if found is None:
            raise RuntimeError("no older build to return to")
        db.execute(
            "UPDATE chunks c SET acl = n.acl FROM live_chunks n WHERE c.build_id = %s"
            " AND (c.source, c.doc_id) = (n.source, n.doc_id)",
            found,
        )
        db.execute("UPDATE builds SET status = 'rejected' WHERE status = 'live'")
        db.execute("UPDATE builds SET status = 'live' WHERE id = %s", found)
        return found[0]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["run", "rollback"])
    parser.add_argument("--allow-shrink", action="append", default=[])
    options = parser.parse_args()
    db = connect()
    if options.action == "rollback":
        print("live build is now", rollback(db))
        return 0
    from embedder import from_environment

    sources = all_sources(Path(os.environ["COMPANY_DATA"]))
    report = run(db, sources, from_environment(), options.allow_shrink)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "live" else 1


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    sys.exit(main())
