"""Keep passages and their vectors in PostgreSQL with pgvector.

Environment: DATABASE_URL
"""
import hashlib
import os
from dataclasses import dataclass
from pathlib import Path

import psycopg
from pgvector.psycopg import register_vector

from embedder import Embedder

SCHEMA = Path(__file__).with_name("schema.sql")


@dataclass(frozen=True)
class Hit:
    id: str
    score: float
    body: str


def connect() -> psycopg.Connection:
    connection = psycopg.connect(os.environ["DATABASE_URL"], autocommit=True)
    connection.execute(SCHEMA.read_text(encoding="utf-8"))
    register_vector(connection)
    return connection


def body_hash(body: str) -> str:
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def sync(db: psycopg.Connection, items: list[dict], embedder: Embedder) -> dict[str, int]:
    """Make the table match items: embed what is new or changed, delete what is gone."""
    if not items:
        raise ValueError("no items: refusing to empty the table")
    known = dict(db.execute("SELECT id, body_hash FROM passages WHERE model = %s", [embedder.name]))
    changed = [item for item in items if known.get(item["id"]) != body_hash(item["text"])]
    vectors = embedder.embed([item["text"] for item in changed]) if changed else []
    gone = list(known.keys() - {item["id"] for item in items})

    with db.transaction():  # readers see the old state or the new one, never half
        with db.cursor() as cursor:
            cursor.executemany(
                """INSERT INTO passages (model, id, department, body, body_hash, embedding)
                   VALUES (%s, %s, %s, %s, %s, %s)
                   ON CONFLICT (model, id) DO UPDATE SET
                       body = excluded.body, body_hash = excluded.body_hash,
                       embedding = excluded.embedding, updated_at = now()""",
                [(embedder.name, item["id"], item.get("department", "ALL"), item["text"],
                  body_hash(item["text"]), vector) for item, vector in zip(changed, vectors)])
            # the department can change while the text stays the same
            cursor.executemany(
                """UPDATE passages SET department = %s, updated_at = now()
                   WHERE model = %s AND id = %s AND department <> %s""",
                [(d, embedder.name, item["id"], d)
                 for item in items for d in [item.get("department", "ALL")]])
            cursor.execute("DELETE FROM passages WHERE model = %s AND id = ANY(%s)",
                           [embedder.name, gone])
    return {"embedded": len(changed), "deleted": len(gone), "total": len(items)}


def search(db: psycopg.Connection, question: str, embedder: Embedder, k: int = 4,
           department: str | None = None, floor: float | None = None) -> list[Hit]:
    """The k nearest passages, best first. With a floor, weak ones are dropped."""
    vector = embedder.embed([question])[0]
    where, values = "model = %(model)s", {"model": embedder.name, "vector": vector, "k": k}
    if department:
        where += " AND department IN (%(department)s, 'ALL')"
        values["department"] = department
    rows = db.execute(
        f"""SELECT id, 1 - (embedding <=> %(vector)s) AS score, body
            FROM passages WHERE {where}
            ORDER BY embedding <=> %(vector)s LIMIT %(k)s""", values).fetchall()
    return [Hit(*row) for row in rows if floor is None or row[1] >= floor]
