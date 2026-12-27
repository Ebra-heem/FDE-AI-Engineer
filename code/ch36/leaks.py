"""What still leaves after each step? Usage: python leaks.py messages.jsonl [found.json]

The answers of the local model are kept in found.json; delete it to ask again.
"""

import json
import re
import sys
import unicodedata
from pathlib import Path

from redact import scrub


def left(private: str, text: str) -> bool:
    """True when any word of the private text can still be read."""
    text = re.sub(r"\[[A-Z]+_\d+\]", " ", unicodedata.normalize("NFC", text)).lower()
    private = unicodedata.normalize("NFC", private).lower()
    letters = r"[\w\u0980-\u09ff]"
    words = [w for w in re.findall(f"{letters}+", private) if len(w) > 1]
    return any(re.search(f"(?<!{letters}){re.escape(w)}", text) for w in words)


def main(messages: str, cache: str = "found.json") -> None:
    rows = [json.loads(x) for x in Path(messages).read_text("utf-8").splitlines()]
    if not Path(cache).exists():
        from names import find

        found = {row["id"]: find(row["text"]) for row in rows}
        Path(cache).write_text(
            json.dumps(found, ensure_ascii=False, indent=1), "utf-8"
        )
    found = json.loads(Path(cache).read_text("utf-8"))
    total = sum(len(row["private"]) for row in rows)
    for step in ("nothing", "shapes", "shapes + login name", "+ local model"):
        leaks, harmless = [], 0
        for row in rows:
            names = [row["login"]] if "login" in step or "local" in step else []
            names += found[row["id"]] if "local" in step else []
            done = scrub(row["text"], names)
            text = row["text"] if step == "nothing" else done.text
            leaks += [(row["id"], p) for p in row["private"] if left(p, text)]
            harmless += bool(done.private) and not row["private"]
        print(
            f"{step:22}{len(leaks):>3} of {total} leave, clean messages cut: {harmless}"
        )
    print("still leaving:", *leaks, sep="\n  ")


if __name__ == "__main__":
    main(*sys.argv[1:])
