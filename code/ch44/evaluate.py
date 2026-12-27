"""Run the golden set and write the evaluation report.

Usage: python evaluate.py results/simple.jsonl [questions.jsonl]    (goes on after a stop)
       python evaluate.py --report results/simple.jsonl results/agent.jsonl
"""

import json
import re
import sys
import unicodedata
from collections import defaultdict
from math import sqrt
from pathlib import Path
from statistics import mean, median

BAR = 0.90  # agreed with the head of support on day 3, see docs/scope.md


def lines(path) -> list[dict]:
    return [json.loads(x) for x in Path(path).read_text("utf-8").splitlines() if x]


def same(text: str) -> str:
    """One spelling for য় (chapter 43), one kind of digits."""
    text = unicodedata.normalize("NFC", text)
    return "".join(str(unicodedata.digit(c)) if c.isdigit() else c for c in text)


def faults(case: dict, done: dict) -> list[str]:
    text = same(done["draft"]) if done["status"] == "ok" else ""
    if case["none"] == "either" and done["status"] == "no_draft":
        return []
    if case["none"] is True:
        wrong = (
            []
            if done["status"] == "no_draft"
            else [f"wrote a draft ({done['status']})"]
        )
        return wrong + [f"says {p}" for p in case["must_not"] if p in done["draft"]]
    if done["status"] != "ok":
        return [f"{done['status']} {'; '.join(done['problems'])}".strip()]
    wrong = [
        f"does not say {p}"
        for p in case["must"]
        if not re.search(same(p), text, re.I)
    ]
    wrong += [f"says {p}" for p in case["must_not"] if re.search(same(p), text, re.I)]
    return wrong + [
        f"does not cite {s}" for s in case["sources"] if f"[{s}]" not in text
    ]


def between(good: int, total: int, z: float = 1.96) -> tuple[float, float]:
    share, size = good / total, 1 + z * z / total
    half = z * sqrt(share * (1 - share) / total + z * z / (4 * total * total))
    middle = share + z * z / (2 * total)
    return (middle - half) / size, (middle + half) / size


def report(paths: list[str]) -> str:
    first = lines(paths[0])[0]["id"]
    sets = [lines("golden.jsonl"), lines("new_questions.jsonl")]
    cases = {c["id"]: c for s in sets if s[0]["id"] == first for c in s}
    out = [
        "# Evaluation report",
        "",
        f"{len(cases)} questions, agreed bar {BAR:.0%}.",
        "",
    ]
    out += [
        "| | " + " | ".join(Path(p).stem for p in paths) + " |",
        "|---|" + "---|" * len(paths),
    ]
    table, runs = defaultdict(list), [lines(p) for p in paths]
    for rows in runs:
        for r in rows:  # grade again: a repaired question needs no new model calls
            r["wrong"] = faults(cases[r["id"]], r) if r["id"] in cases else []
        if {r["id"] for r in rows} != cases.keys():
            raise SystemExit("a run is not complete")
        good = [r["id"] for r in rows if not r["wrong"]]
        low, high = between(len(good), len(rows))
        table["Right"].append(
            f"{len(good)} of {len(rows)} ({len(good) / len(rows):.0%})"
        )
        table["Range for other questions"].append(f"{low:.0%} to {high:.0%}")
        bad = [r["id"] for r in rows if r["wrong"] and cases[r["id"]].get("critical")]
        table["Critical questions wrong"].append(", ".join(bad) or "none")
        for kind in dict.fromkeys(c["kind"] for c in cases.values()):
            part = [r for r in rows if cases[r["id"]]["kind"] == kind]
            table[f"- {kind}"].append(
                f"{sum(not r['wrong'] for r in part)} of {len(part)}"
            )
        table["Tokens in / out, average"].append(
            f"{mean(r['tokens']['in'] for r in rows):.0f} / {mean(r['tokens']['out'] for r in rows):.0f}"
        )
        table["Model calls, average"].append(f"{mean(r['calls'] for r in rows):.2f}")
        table["Seconds, median (our test machine)"].append(
            f"{median(r['ms'] for r in rows) / 1000:.1f}"
        )
    out += [
        f"| {name} | " + " | ".join(cells) + " |" for name, cells in table.items()
    ]
    for path, rows in zip(paths, runs):
        out += ["", f"## What went wrong: {Path(path).stem}", ""]
        for r in rows:
            if r["wrong"]:
                out.append(f"- **{r['id']}** {cases[r['id']]['q']}")
                out.append(f"  - {'; '.join(r['wrong'])}")
                out.append(f"  - draft: {' '.join(r['draft'].split())}")
    return "\n".join(out) + "\n"


def main(target: str, questions: str = "golden.jsonl") -> None:
    from desk import draft

    path = Path(target)
    path.parent.mkdir(exist_ok=True)
    done = {row["id"] for row in lines(path)} if path.exists() else set()
    with path.open("a", encoding="utf-8") as out:
        for case in lines(questions):
            if case["id"] in done:
                continue
            made = draft(case["q"])
            keep = {
                k: made[k]
                for k in ("status", "draft", "problems", "tokens", "calls", "ms")
            }
            row = {"id": case["id"], "wrong": faults(case, made)} | keep
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            out.flush()


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["--report", *paths] if paths:
            Path("docs/eval-report.md").write_text(report(paths), "utf-8")
            print(report(paths))
        case [_] | [_, _] as names:
            main(*names)
        case _:
            sys.exit(__doc__)
