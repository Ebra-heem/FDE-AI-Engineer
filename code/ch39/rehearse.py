"""On the morning of the demo: ask every question again, against the same data.

python rehearse.py FOLDER_OF_POC demo.json          asks, prints, writes tape.json
python rehearse.py FOLDER_OF_POC demo.json --check  is the data still the same?

Environment: the same as for poc.py of chapter 38.
"""

import hashlib
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

TAPE = Path("tape.json").resolve()


def fingerprint(folder: Path) -> dict:
    """Changes when somebody builds again or changes the model."""
    store = hashlib.sha256((folder / "store.json").read_bytes()).hexdigest()[:12]
    code = hashlib.sha256((folder / "poc.py").read_bytes()).hexdigest()[:12]
    return {"store": store, "code": code, "model": os.environ.get("MODEL", "")}


def rehearse(ask, right, plan: list[dict], times: int = 2) -> list[dict]:
    """`say` is what we will type. `room` is how other people may ask the same."""
    lines = [(part, "say", part["say"]) for part in plan for _ in range(times)]
    lines += [(part, "room", q) for part in plan for q in part["room"]]
    answers = ask([question for _, _, question in lines])
    return [
        {
            "kind": kind,
            "question": question,
            "answer": answer["answer"],
            "files": answer["files"],
            "ok": right(part, answer["answer"]),
        }
        for (part, kind, question), answer in zip(lines, answers)
    ]


def main(folder: Path, plan: Path, check: bool) -> None:
    now = fingerprint(folder)
    if check:
        before = json.loads(TAPE.read_text("utf-8"))
        changed = [key for key in now if now[key] != before["what"][key]]
        sys.exit(f"CHANGED since {before['at']}: {changed}" if changed else 0)
    parts = json.loads(plan.read_text("utf-8"))
    sys.path.insert(0, str(folder))
    os.chdir(folder)  # poc.py looks for store.json where it runs
    from poc import ask, right

    start = time.monotonic()
    rows = rehearse(ask, right, parts)
    for row in rows:
        mark = "    " if row["ok"] else "LOOK"
        print(f"{mark} {row['kind']:5}{row['question']}\n          {row['answer']}")
    bad = [row for row in rows if not row["ok"]]
    print(f"\n{len(bad)} of {len(rows)} to read before you go")
    print(
        f"about {(time.monotonic() - start) / len(rows):.0f} seconds for each answer"
    )
    tape = {"at": datetime.now().isoformat(timespec="minutes"), "what": now}
    text = json.dumps(tape | {"rows": rows}, ensure_ascii=False, indent=1)
    TAPE.write_text(text, "utf-8")


if __name__ == "__main__":
    match sys.argv[1:]:
        case [folder, plan, *rest]:
            main(Path(folder).resolve(), Path(plan), "--check" in rest)
        case _:
            sys.exit(__doc__)
