"""Four ways to refresh an index, the same two days, and what is wrong afterwards."""

from dataclasses import dataclass, replace

from sync import hash_of


@dataclass(frozen=True)
class File:
    body: str
    acl: str
    modified: int  # the day in the file's own timestamp


def day_one() -> dict[str, File]:
    return {f"doc-{n:02}": File(f"text {n}", "everyone", 1) for n in range(1, 41)}


def day_two() -> dict[str, File]:
    files = day_one()
    for name in ("doc-01", "doc-02", "doc-03"):
        files[name] = replace(files[name], body="new " + files[name].body, modified=2)
    # an older version was copied back from a backup, with its old timestamp
    files["doc-04"] = replace(files["doc-04"], body="restored text", modified=0)
    # touched by a virus scanner: new timestamp, same text
    for name in ("doc-05", "doc-06", "doc-07", "doc-08"):
        files[name] = replace(files[name], modified=2)
    for name in ("doc-09", "doc-10"):
        files[name] = replace(files[name], acl="staff")
    del files["doc-11"], files["doc-12"]
    files["doc-13b"] = replace(files.pop("doc-13"), modified=1)  # renamed
    return files


def append(index: list, files: dict, seen: dict) -> int:
    index += [(name, f.body, f.acl) for name, f in files.items()]
    return len(files)


def by_time(index: list, files: dict, seen: dict) -> int:
    todo = {n: f for n, f in files.items() if f.modified > seen.get("day", 0)}
    index[:] = [row for row in index if row[0] not in todo]
    index += [(name, f.body, f.acl) for name, f in todo.items()]
    seen["day"] = seen.get("day", 0) + 1
    return len(todo)


def by_text_hash(index: list, files: dict, seen: dict) -> int:
    todo = {n: f for n, f in files.items() if seen.get(n) != hash_of(f.body)}
    index[:] = [row for row in index if row[0] not in todo]
    index += [(name, f.body, f.acl) for name, f in todo.items()]
    seen.update({n: hash_of(f.body) for n, f in todo.items()})
    return len(todo)


def rebuild_with_cache(index: list, files: dict, seen: dict) -> int:
    texts = {hash_of(f.body) for f in files.values()}
    index[:] = [(name, f.body, f.acl) for name, f in files.items()]
    new = texts - seen.keys()
    seen.update(dict.fromkeys(texts))
    return len(new)


print(
    f"{'method':<20}{'old text':>10}{'deleted':>9}{'access':>8}{'missing':>9}{'embedded':>10}"
)
for method in (append, by_time, by_text_hash, rebuild_with_cache):
    index, seen = [], {}
    method(index, day_one(), seen)
    embedded = method(index, today := day_two(), seen)
    names = [row[0] for row in index]
    old_text = sum(n in today and body != today[n].body for n, body, _ in index)
    ghosts = sum(name not in today for name in names)
    access = sum(n in today and acl != today[n].acl for n, _, acl in index)
    missing = len(today.keys() - set(names))
    print(
        f"{method.__name__:<20}{old_text:>10}{ghosts:>9}{access:>8}{missing:>9}"
        f"{embedded:>10}"
    )
