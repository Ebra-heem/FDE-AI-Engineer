"""The agreement: which questions, which rule, which pass mark. Sealed by hash.

Usage: python agreement.py seal "who, and why"    after a meeting, never before
       python agreement.py check
"""

import datetime
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
SEALED = ("questions.jsonl", "rule.json", "pass_mark.json")


class AgreementBroken(Exception):
    """A sealed file changed after the customer agreed to it."""


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def seal(agreed: str, folder: Path = HERE) -> dict:
    """Record what was agreed. Older versions stay in the file."""
    path = folder / "agreement.json"
    history = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    entry = {
        "version": len(history) + 1,
        "date": datetime.date.today().isoformat(),
        "agreed": agreed,
        "files": {name: digest(folder / name) for name in SEALED},
    }
    text = json.dumps(history + [entry], ensure_ascii=False, indent=2)
    path.write_text(text + "\n", encoding="utf-8")
    return entry


def check(folder: Path = HERE) -> dict:
    """Return the current version, or raise if a sealed file was edited."""
    path = folder / "agreement.json"
    if not path.exists():
        raise AgreementBroken("nothing is agreed yet: run `agreement.py seal`")
    current = json.loads(path.read_text(encoding="utf-8"))[-1]
    changed = [n for n in SEALED if digest(folder / n) != current["files"][n]]
    if changed:
        names = ", ".join(changed)
        raise AgreementBroken(f"changed since version {current['version']}: {names}")
    return current


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "seal":
        print(f"sealed version {seal(sys.argv[2])['version']}")
    elif sys.argv[1:] == ["check"]:
        try:
            print(f"agreement version {check()['version']} is intact")
        except AgreementBroken as err:
            sys.exit(f"AGREEMENT BROKEN: {err}")
    else:
        sys.exit(__doc__)
