"""Load both organizations, or search as one person.

Usage:
  python kb.py load
  python kb.py ask rafi "একজন lecturer-এর বেতন কত?"

The name on the command line is for learning only. In an application the user comes
from the signed-in session.
"""
import sys

from caller import Directory
from campus import read_jsonl
from embedder import from_environment
from secure_store import connect_owner, connect_reader, search, sync

SOURCES = {"nabadiganta": "documents.jsonl", "saodaghor": "other_tenant.jsonl"}


def main(argv: list[str]) -> int:
    if argv[1:] == ["load"]:
        embedder = from_environment()
        with connect_owner() as db:
            for tenant, path in SOURCES.items():
                print(tenant, sync(db, tenant, read_jsonl(path), embedder))
        return 0
    if len(argv) != 4 or argv[1] != "ask":
        print(__doc__, file=sys.stderr)
        return 2
    try:
        caller = Directory("people.json").caller(argv[2])
    except PermissionError as error:
        print(error, file=sys.stderr)
        return 1
    with connect_reader() as db:
        for hit in search(db, caller, argv[3], from_environment()):
            print(f"{hit.score:.2f} {hit.id} {hit.body}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
