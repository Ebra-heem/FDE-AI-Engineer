"""python search.py GROUPS "question"      for example: everyone,staff"""

import sys

from embedder import from_environment
from sync import connect


def search(db, embedder, groups: list[str], question: str, limit: int = 3) -> list:
    vector = embedder.embed([question])[0]
    return db.execute(
        "SELECT round((1 - (embedding <=> %s))::numeric, 2), source, doc_id, body, built_at"
        " FROM live_chunks WHERE acl && %s ORDER BY embedding <=> %s LIMIT %s",
        (vector, groups, vector, limit),
    ).fetchall()


if __name__ == "__main__":
    found = search(connect(), from_environment(), sys.argv[1].split(","), sys.argv[2])
    for score, source, doc_id, body, built_at in found:
        print(score, f"{source}/{doc_id}", f"(built {built_at:%d %b %H:%M})")
        print("    ", body.splitlines()[-1])
