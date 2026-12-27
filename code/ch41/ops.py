"""Everything the operator does, one command for each. Usage: python ops.py COMMAND

status                    is it well, which version, since when no error
release VERSION SHARE     give VERSION to SHARE percent of the people (0 to 100)
finish                    the new version becomes the stable one
rollback                  everybody back to the stable version, now
canary                    compare the new version with the stable one
rebuild                   make the index again from handbook.md
backup                    copy the index and check the copy
restore FILE              put a checked copy back, keep the damaged one
new-token                 add a token; the old one still works
drop-old-token            only the newest token works

Environment: HOME_DIR (default: here), URL (default: http://127.0.0.1:8000)
"""

import json
import os
import re
import secrets
import shutil
import sqlite3
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

HOME = Path(os.environ.get("HOME_DIR", Path(__file__).parent))
URL = os.environ.get("URL", "http://127.0.0.1:8000")
MIN_CALLS = 50  # below this the canary has nothing to say


def write(path: Path, text: str) -> None:
    """All or nothing: the app never reads half a file."""
    part = path.with_name(path.name + ".part")
    part.write_text(text, "utf-8")
    os.replace(part, path)


def note(what: str) -> None:
    with open(HOME / "ops.log", "a", encoding="utf-8") as file:
        who = os.environ.get("USER", "?")
        file.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {who} {what}\n")


def current() -> dict:
    return json.loads((HOME / "release.json").read_text("utf-8"))


def release(version: str, share: str) -> str:
    percent = int(share)
    if not 0 <= percent <= 100:
        sys.exit("SHARE must be from 0 to 100")
    settings = json.loads((HOME / "versions" / f"{version}.json").read_text("utf-8"))
    if missing := {"model", "prompt"} - settings.keys():
        sys.exit(f"{version} has no {', '.join(sorted(missing))}. Nothing changed")
    now = current() | {"next": version, "share": percent}
    write(HOME / "release.json", json.dumps(now | {"since": since()}))
    return f"{version} for {percent}%, {now['stable']} for the others"


def since() -> str:
    return datetime.now().isoformat(timespec="seconds")


def finish() -> str:
    now = current()
    if now["share"] < 100:
        sys.exit(f"{now['next']} has only {now['share']}%. First: release to 100")
    write(
        HOME / "release.json", json.dumps(now | {"stable": now["next"], "share": 0})
    )
    return f"{now['next']} is stable"


def rollback() -> str:
    now = current()
    write(HOME / "release.json", json.dumps(now | {"share": 0, "since": since()}))
    return f"everybody has {now['stable']}"


def calls(version: str, start: str) -> list[dict]:
    after = datetime.fromisoformat(start).timestamp()
    if not (HOME / "log.jsonl").exists():
        return []
    lines = (HOME / "log.jsonl").read_text("utf-8").splitlines()
    rows = [json.loads(line) for line in lines]
    return [r for r in rows if r["version"] == version and r["at"] >= after]


def canary() -> str:
    now = current()
    new, old = calls(now["next"], now["since"]), calls(now["stable"], now["since"])
    bad, normal = (sum(r["result"] != "ok" for r in rows) for rows in (new, old))
    text = f"{now['next']}: {bad} of {len(new)} failed. "
    text += f"{now['stable']}: {normal} of {len(old)} failed.\n"
    if bad >= 5 and bad / len(new) > 3 * (normal + 1) / (len(old) + 1):
        return text + "ROLL BACK"
    if len(new) < MIN_CALLS:
        return text + f"WAIT, fewer than {MIN_CALLS} calls"
    return text + "No more errors than before. Now read 20 answers of the new version"


def rebuild() -> str:
    pieces = re.split(r"(?m)^(?=# )", (HOME / "handbook.md").read_text("utf-8"))
    pieces = [piece.strip() for piece in pieces if piece.strip()]
    if not pieces:
        sys.exit("handbook.md is empty. The old index stays")
    new = HOME / "index.db.part"
    new.unlink(missing_ok=True)
    db = sqlite3.connect(new)
    db.execute("CREATE VIRTUAL TABLE passages USING fts5(text)")
    db.executemany("INSERT INTO passages VALUES (?)", [(p,) for p in pieces])
    db.commit()
    db.close()
    os.replace(new, HOME / "index.db")
    return f"{len(pieces)} passages"


def good(path: Path) -> int:
    """How many passages can be read. Raises when the file is damaged."""
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise sqlite3.DatabaseError("damaged")
        return db.execute("SELECT count(*) FROM passages").fetchone()[0]
    finally:
        db.close()


def backup() -> str:
    folder = HOME / "backups"
    folder.mkdir(exist_ok=True)
    target = folder / f"index-{datetime.now():%Y%m%d-%H%M%S}.db"
    good(HOME / "index.db")  # a copy of a damaged file is not a backup
    db = sqlite3.connect(HOME / "index.db")
    copy = sqlite3.connect(target)
    db.backup(copy)
    copy.close()
    db.close()
    return f"{target} with {good(target)} passages"


def restore(name: str) -> str:
    source = Path(name)
    count = good(source)
    damaged = HOME / f"index.damaged-{datetime.now():%Y%m%d-%H%M%S}.db"
    if (HOME / "index.db").exists():
        shutil.copy2(HOME / "index.db", damaged)
    shutil.copy2(source, HOME / "index.db.part")
    os.replace(HOME / "index.db.part", HOME / "index.db")
    return f"{count} passages are back"


def new_token() -> str:
    tokens = (HOME / "tokens.txt").read_text("utf-8").split()
    if len(tokens) > 1:
        sys.exit("Two tokens already. First: drop-old-token")
    write(HOME / "tokens.txt", "\n".join([*tokens, secrets.token_urlsafe(32)]))
    return (
        "second line of tokens.txt is new. Give it to the callers, then drop the old"
    )


def drop_old_token() -> str:
    tokens = (HOME / "tokens.txt").read_text("utf-8").split()
    if len(tokens) < 2:
        sys.exit("Only one token. Nothing to drop")
    write(HOME / "tokens.txt", tokens[-1])
    return "the old token is dead"


def status() -> str:
    lines = [json.dumps(current())]
    for path in ("healthz", "readyz"):
        try:
            with urllib.request.urlopen(f"{URL}/{path}", timeout=5) as reply:
                lines.append(f"{path}: {reply.status}")
        except urllib.error.HTTPError as err:
            lines.append(f"{path}: {err.code} {err.read().decode()}")
        except OSError as err:
            lines.append(f"{path}: NO ANSWER ({type(err).__name__})")
    copies = sorted((HOME / "backups").glob("index-*.db"))
    lines.append(f"last backup: {copies[-1].name if copies else 'NONE'}")
    return "\n".join(lines)


COMMANDS = {
    "status": status, "release": release, "finish": finish, "rollback": rollback,
    "canary": canary, "rebuild": rebuild, "backup": backup, "restore": restore,
    "new-token": new_token, "drop-old-token": drop_old_token,
}  # fmt: skip


def main(args: list[str]) -> None:
    if not args or args[0] not in COMMANDS:
        sys.exit(__doc__)
    try:
        print(COMMANDS[args[0]](*args[1:]))
    except TypeError:
        sys.exit(__doc__)
    if args[0] not in ("status", "canary"):
        note(" ".join(args))


if __name__ == "__main__":
    main(sys.argv[1:])
