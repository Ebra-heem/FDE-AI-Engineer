"""Store documents with their permissions, and search only what the caller may read.

Environment: OWNER_DATABASE_URL (ingestion), READER_DATABASE_URL (the application)
"""
import hashlib
import os
from contextlib import contextmanager
from pathlib import Path
from typing import Callable, Iterator

import psycopg
from pgvector.psycopg import register_vector

from caller import NAME, Caller
from embedder import Embedder
from store import Hit

SCHEMA = Path(__file__).with_name("schema.sql")


def connect_owner() -> psycopg.Connection:
    db = psycopg.connect(os.environ["OWNER_DATABASE_URL"], autocommit=True)
    db.execute(SCHEMA.read_text(encoding="utf-8"))
    register_vector(db)
    return db


def connect_reader() -> psycopg.Connection:
    db = psycopg.connect(os.environ["READER_DATABASE_URL"], autocommit=True)
    # Policies do not apply to superusers, BYPASSRLS roles or the owner of the table
    free = db.execute("""SELECT rolsuper OR rolbypassrls OR pg_has_role(oid, (
                             SELECT relowner FROM pg_class WHERE oid = 'documents'::regclass), 'MEMBER')
                         FROM pg_roles WHERE rolname = current_user""").fetchone()[0]
    if free:
        db.close()
        raise RuntimeError("the application must not connect as a role that skips the policies")
    register_vector(db)
    return db


def _checked_acl(item: dict) -> list[str]:
    acl = item.get("acl")
    if not isinstance(acl, list) or not acl or not all(
            isinstance(g, str) and NAME.fullmatch(g) for g in acl):
        raise ValueError(f"{item.get('id')}: no usable acl, not loading it")
    return sorted(set(acl))


def sync(db: psycopg.Connection, tenant: str, items: list[dict], embedder: Embedder) -> dict:
    """Make one tenant's rows match the source: text, permissions and deletions."""
    if not items:
        raise ValueError("no items: refusing to empty the table")
    acls = {item["id"]: _checked_acl(item) for item in items}
    hashes = {i["id"]: hashlib.sha256(i["text"].encode("utf-8")).hexdigest() for i in items}
    known = {row[0]: row[1:] for row in db.execute(
        "SELECT id, body_hash, acl FROM documents WHERE tenant = %s AND model = %s",
        [tenant, embedder.name])}
    gone = list(known.keys() - acls.keys())
    moved = [(acls[i], tenant, embedder.name, i) for i in acls.keys() & known.keys()
             if sorted(known[i][1]) != acls[i]]
    # Permissions first and alone: embedding is slow, and a withdrawn right cannot wait for it
    with db.transaction(), db.cursor() as cursor:
        cursor.execute("DELETE FROM documents WHERE tenant = %s AND model = %s AND id = ANY(%s)",
                       [tenant, embedder.name, gone])
        cursor.executemany("""UPDATE documents SET acl = %s, updated_at = now()
                              WHERE tenant = %s AND model = %s AND id = %s""", moved)

    changed = [i for i in items if i["id"] not in known or known[i["id"]][0] != hashes[i["id"]]]
    vectors = embedder.embed([item["text"] for item in changed]) if changed else []
    with db.transaction(), db.cursor() as cursor:
        cursor.executemany(
            """INSERT INTO documents (tenant, model, id, acl, body, body_hash, embedding)
               VALUES (%s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (tenant, model, id) DO UPDATE SET acl = excluded.acl,
                   body = excluded.body, body_hash = excluded.body_hash,
                   embedding = excluded.embedding, updated_at = now()""",
            [(tenant, embedder.name, i["id"], acls[i["id"]], i["text"], hashes[i["id"]], vector)
             for i, vector in zip(changed, vectors)])
        cursor.execute("""INSERT INTO sync_runs VALUES (%s, now())
                          ON CONFLICT (tenant) DO UPDATE SET finished_at = now()""", [tenant])
    return {"embedded": len(changed), "acl_changed": len(moved), "deleted": len(gone)}


@contextmanager
def acting_as(db: psycopg.Connection, caller: Caller) -> Iterator[None]:
    """Tell the database who is asking, for this transaction only."""
    with db.transaction():
        # true = local: the values vanish at the end, so a pooled connection is clean again
        db.execute("SELECT set_config('app.tenant', %s, true), set_config('app.groups', %s, true)",
                   [caller.tenant, ",".join(sorted(caller.groups))])
        yield


def search(db: psycopg.Connection, caller: Caller, question: str, embedder: Embedder, k: int = 4,
           confirm: Callable[[Caller, list[str]], set[str]] | None = None) -> list[Hit]:
    """The k nearest documents among those the caller may read.

    confirm asks the source system again about the few ids we are about to use.
    """
    vector = embedder.embed([question])[0]
    with acting_as(db, caller):
        rows = db.execute(
            """SELECT id, 1 - (embedding <=> %(vector)s) AS score, body FROM documents
               WHERE model = %(model)s AND tenant = %(tenant)s AND acl && %(groups)s
               ORDER BY embedding <=> %(vector)s LIMIT %(k)s""",
            {"vector": vector, "model": embedder.name, "tenant": caller.tenant,
             "groups": sorted(caller.groups), "k": k}).fetchall()
    hits = [Hit(*row) for row in rows]
    if confirm and hits:
        allowed = confirm(caller, [hit.id for hit in hits])
        hits = [hit for hit in hits if hit.id in allowed]
    return hits


def read_document(db: psycopg.Connection, caller: Caller, document_id: str) -> str | None:
    """The text behind a citation link. Missing and forbidden look the same on purpose."""
    with acting_as(db, caller):
        row = db.execute("SELECT body FROM documents WHERE tenant = %s AND id = %s LIMIT 1",
                         [caller.tenant, document_id]).fetchone()
    return row[0] if row else None
