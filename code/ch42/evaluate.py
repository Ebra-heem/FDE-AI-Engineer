"""Milestone 4: is the right file found, and is the answer right?

Usage: python evaluate.py [results.jsonl [questions.jsonl]]    writes one line for each question
Environment: DATABASE_URL (role campus_app), MODEL, OPENAI_*, EMBED_MODEL
"""

import json
import os
import re
import sys
from pathlib import Path

from campus.answer import answer
from campus.pg_store import connect, search


def judge(row: dict, result: dict) -> str:
    """right, wrong, or quiet: no answer although the documents have one."""
    said = result["status"] == "answered"
    if row["file"] is None:
        return "wrong" if said else "right"
    if not said:
        return "quiet"
    text = result["answer"]
    return (
        "right"
        if all(re.search(p, text, re.IGNORECASE) for p in row["must"])
        else "wrong"
    )


def main(target: str = "results.jsonl", golden: str = "golden.jsonl") -> None:
    rows = [
        json.loads(x) for x in Path(golden).read_text("utf-8").splitlines()
    ]
    path = Path(target)
    # A file from a run that was stopped: go on after its last line
    lines = path.read_text("utf-8").splitlines() if path.exists() else []
    done = [json.loads(line) for line in lines]
    with connect(os.environ["DATABASE_URL"]) as db, path.open(
        "a", encoding="utf-8"
    ) as out:
        for row in rows[len(done) :]:
            passages = search(db, row["q"], row.get("groups", []))
            files = [p["file"] for p in passages]
            place = files.index(row["file"]) + 1 if row["file"] in files else 0
            result = answer(row["q"], passages)
            done.append(
                row | {"place": place, "result": result, "mark": judge(row, result)}
            )
            out.write(json.dumps(done[-1], ensure_ascii=False) + "\n")
            out.flush()
    has = [d for d in done if d["file"]]
    print(
        f"right file in the first 4: {sum(d['place'] > 0 for d in has)} of {len(has)}"
    )
    print(
        f"right file first:          {sum(d['place'] == 1 for d in has)} of {len(has)}"
    )
    for name, part in (
        ("has an answer", has),
        ("has none", [d for d in done if not d["file"]]),
    ):
        marks = [d["mark"] for d in part]
        print(
            f"{name:14}",
            *(f"{m} {marks.count(m)}" for m in ("right", "quiet", "wrong")),
        )
    for d in done:
        if d["mark"] != "right":
            print(f"{d['mark']:6}{d['q']}\n      {d['result']}")


if __name__ == "__main__":
    main(*sys.argv[1:])
