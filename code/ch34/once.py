"""Do an action once, even when the same request arrives again. Needs once.sql."""

from psycopg import Connection
from psycopg.types.json import Jsonb


class OtherRequest(Exception):
    """The same key came with different data. That is a bug in the caller."""


def once(db: Connection, key: str, request: dict, action) -> dict:
    """`action(request)` must finish in this database, inside this transaction."""
    with db.transaction():
        new = db.execute(
            "INSERT INTO done_actions (key, request) VALUES (%s, %s) "
            "ON CONFLICT (key) DO NOTHING RETURNING key",
            (key, Jsonb(request)),
        ).fetchone()
        if new:
            result = action(request)
            db.execute(
                "UPDATE done_actions SET result = %s WHERE key = %s",
                (Jsonb(result), key),
            )
            return result
    old, result = db.execute(
        "SELECT request, result FROM done_actions WHERE key = %s", (key,)
    ).fetchone()
    if old != request:
        raise OtherRequest(key)
    return result
