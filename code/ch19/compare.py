"""Ask every question as every person, in three ways, and count the leaks.

Usage: python compare.py       (after: python kb.py load)
"""
import sys

from caller import Directory
from campus import read_jsonl
from embedder import from_environment
from secure_store import connect_owner, connect_reader, search
from store import Hit

K = 4
PEOPLE = ("rafi", "tahmina", "habib")


def flat(db, embedder, tenant: str, question: str, k: int) -> list[Hit]:
    """The mistake: search everything, as if permissions did not exist."""
    vector = embedder.embed([question])[0]
    return [Hit(*row) for row in db.execute(
        """SELECT id, 1 - (embedding <=> %s) AS score, body FROM documents
           WHERE tenant = %s AND model = %s ORDER BY embedding <=> %s LIMIT %s""",
        [vector, tenant, embedder.name, vector, k])]


def main() -> int:
    acl = {item["id"]: set(item["acl"]) for item in read_jsonl("documents.jsonl")}
    cases, embedder = read_jsonl("questions.jsonl"), from_environment()
    directory = Directory("people.json")
    print(f"{'person':<9} {'method':<14} {'leaked':>6} {'questions':>9} {'fewer than 4':>12}"
          f" {'found':>7}")
    with connect_owner() as owner, connect_reader() as reader:
        for user in PEOPLE:
            caller = directory.caller(user)
            may_read = {i for i, groups in acl.items() if groups & caller.groups}
            possible = [c for c in cases if set(c["answers"]) & may_read]
            methods = {
                "no filter": lambda q: flat(owner, embedder, caller.tenant, q, K),
                "filter after": lambda q: [h for h in flat(owner, embedder, caller.tenant, q, K)
                                           if h.id in may_read],
                "filter before": lambda q: search(reader, caller, q, embedder, K)}
            for name, method in methods.items():
                results = {c["id"]: [h.id for h in method(c["question"])] for c in cases}
                leaked = [len(set(ids) - may_read) for ids in results.values()]
                short = sum(len(ids) < K for ids in results.values())
                found = sum(bool(set(c["answers"]) & set(results[c["id"]])) for c in possible)
                print(f"{user:<9} {name:<14} {sum(leaked):>6} {sum(map(bool, leaked)):>9}"
                      f" {short:>12} {found:>3} of {len(possible):<2}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
