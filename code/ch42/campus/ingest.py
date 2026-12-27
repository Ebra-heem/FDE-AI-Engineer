"""Milestone 2 and 3: bring the folder into the database, again and again.

Usage: python -m campus.ingest docs      Environment: OWNER_DATABASE_URL, EMBED_MODEL
"""

import hashlib
import os
import sys
from pathlib import Path

from .embed import embed
from .pg_store import connect
from .pieces import cut, words
from .read import Unreadable, read

READERS = {"all", "teachers", "staff"}


def fingerprint(path: Path, readers: str) -> str:
    """Changes with the content and also when the file moves to another folder."""
    return hashlib.sha256(readers.encode() + b"\0" + path.read_bytes()).hexdigest()


def sync(db, folder: Path) -> dict[str, list[str]]:
    report = {"new": [], "same": [], "gone": [], "unreadable": []}
    paths = {p.name: p for p in sorted(folder.rglob("*")) if p.is_file()}
    if not paths:
        raise SystemExit("the folder is empty. Wrong path? Nothing was deleted")
    known = {r["file"]: r["sha"] for r in db.execute("SELECT file, sha FROM files")}
    for name in known.keys() - paths.keys():
        db.execute("DELETE FROM files WHERE file = %s", (name,))
        report["gone"].append(name)
    for name, path in paths.items():
        readers = path.relative_to(folder).parts[0]
        if readers not in READERS:
            report["unreadable"].append(
                f"{name}: folder {readers} says nothing about readers"
            )
            continue
        sha = fingerprint(path, readers)
        if known.get(name) == sha:
            report["same"].append(name)
            continue
        try:
            pieces = cut(read(path), name)
        except Unreadable as err:
            report["unreadable"].append(f"{name}: {err}")
            continue
        with db.transaction():  # a reader sees the old version or the new one, no mix
            db.execute("DELETE FROM files WHERE file = %s", (name,))
            db.execute(
                "INSERT INTO files (file, readers, sha) VALUES (%s, %s, %s)",
                (name, readers, sha),
            )
            for body, vector in zip(pieces, embed(pieces)):
                db.execute(
                    "INSERT INTO pieces (file, readers, body, words, vector) "
                    "VALUES (%s, %s, %s, array_to_tsvector(%s), %s)",
                    (name, readers, body, sorted(set(words(body))), vector),
                )
        report["new"].append(f"{name}: {len(pieces)} pieces")
    db.commit()
    return report


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    with connect(os.environ["OWNER_DATABASE_URL"]) as database:
        for kind, names in sync(database, Path(sys.argv[1])).items():
            for name in names:
                print(f"{kind:11}{name}")
