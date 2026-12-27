"""Put both layers side by side, name the cause of every failure, and report.

Usage: python scorecard.py hybrid rerank      before, after
Reads hits, answers and people.jsonl. Writes report.md for the customer.
"""

import json
import sys
from collections import Counter

from grading import interval
from search_score import BOOK, HERE, hit, read_jsonl

CAUSES = {
    "good": "Right, and backed by the notices",
    "not fetched": "Search did not bring the right notice",
    "guessed": "The notices hold no answer, but the assistant gave one",
    "unsupported": "Says something that the notices it was given do not say",
    "incomplete": "Had the right notice, but did not answer the question",
}


def cause(needs: list[str], hits: list[str], correct: bool, faithful: bool) -> str:
    """One cause for each answer: the earliest step that went wrong."""
    if correct and faithful:
        return "good"
    if needs and not hit(needs, hits, len(hits)):
        return "not fetched"
    if not needs and not correct and not faithful:
        return "guessed"
    return "incomplete" if faithful else "unsupported"


def score(name: str) -> dict:
    golden = {c["id"]: c for c in read_jsonl(BOOK / "ch26" / "golden.jsonl")}
    people = {
        p["id"]: p for p in read_jsonl(HERE / "people.jsonl") if p["run"] == name
    }
    rows = read_jsonl(HERE / f"answers-{name}.jsonl")
    if missing := [r["id"] for r in rows if r["id"] not in people]:
        sys.exit(f"nobody has read {missing} of {name} yet")
    for row in rows:
        case, person = golden[row["id"]], people[row["id"]]
        row |= {"needs": case["notices"], "question": case["question"]}
        row |= {"correct": person["correct"], "faithful": person["faithful"]}
        row["cause"] = cause(
            row["needs"], row["hits"], row["correct"], row["faithful"]
        )
    asked = [r for r in rows if r["needs"]]
    return {
        "rows": rows,
        "found": (sum(hit(r["needs"], r["hits"], 99) for r in asked), len(asked)),
        "faithful": (sum(r["faithful"] for r in rows), len(rows)),
        "correct": (sum(r["correct"] for r in rows), len(rows)),
        "causes": Counter(r["cause"] for r in rows),
    }


def cell(pair: tuple[int, int]) -> str:
    low, high = interval(*pair)
    return f"{pair[0]} of {pair[1]} ({low:.0%} to {high:.0%})"


def report(before: dict, after: dict, bar: dict) -> str:
    lines = [
        "# How good are the answers?",
        "",
        "| Question we asked | Before | Now | Agreed bar |",
        "|---|---|---|---|",
    ]
    names = {
        "found": "Did search bring the right notice?",
        "faithful": "Does the answer stay within the notices?",
        "correct": "Is the answer right and complete?",
    }
    for key, text in names.items():
        lines.append(
            f"| {text} | {cell(before[key])} | {cell(after[key])} | {bar[key]} |"
        )
    lines += [f"| Staff on the same questions | | {bar['staff']} | |", ""]
    lines += [
        "## Why answers failed",
        "",
        "| Cause | Before | Now |",
        "|---|---|---|",
    ]
    for key, text in CAUSES.items():
        if key != "good":
            lines.append(
                f"| {text} | {before['causes'][key]} | {after['causes'][key]} |"
            )
    lines += ["", "## Every failure now", ""]
    for r in after["rows"]:
        if r["cause"] != "good":
            lines.append(f"- **{r['id']}** ({r['cause']}) {r['question']}")
            lines.append(f"  - {' '.join(r['answer'].split())}")
    return "\n".join(lines) + "\n"


def main(old: str, new: str) -> None:
    bar = json.loads((HERE / "bar.json").read_text(encoding="utf-8"))
    text = report(score(old), score(new), bar)
    (HERE / "report.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
