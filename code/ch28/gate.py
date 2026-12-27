"""Decide whether a new prompt may be merged, from two score sheets.

Usage: python gate.py baseline.json sheets/v5.json
       python gate.py --release baseline.json prompts/live.txt
Exit code 0 allow, 1 block, 2 cannot judge. Anything but 0 stops the pipeline.
"""

import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def solid(sheet: dict) -> list[str]:
    """Questions that passed every run."""
    return [cid for cid, runs in sheet["passed"].items() if all(runs)]


def compare(old: dict, new: dict) -> dict[str, list[str]]:
    """Sort the questions that changed. Solid -> mostly wrong is broken."""
    change = {"broken": [], "shaky": [], "fixed": []}
    for cid, runs in new["passed"].items():
        before = old["passed"][cid]
        if all(before) and not all(runs):
            mostly_wrong = sum(runs) * 2 < len(runs)
            change["broken" if mostly_wrong else "shaky"].append(cid)
        elif all(runs) and not all(before):
            change["fixed"].append(cid)
    return change


def not_comparable(old: dict, new: dict) -> list[str]:
    parts = old["exam"].keys() | new["exam"].keys()
    return sorted(p for p in parts if old["exam"].get(p) != new["exam"].get(p))


def reasons_to_block(old: dict, new: dict, rule: dict) -> list[str]:
    reasons, good = [], solid(new)
    if len(good) < rule["minimum"]:
        reasons.append(
            f"{len(good)} solid questions, the minimum is {rule['minimum']}"
        )
    if broken := compare(old, new)["broken"]:
        reasons.append(f"newly broken: {', '.join(broken)}")
    if lost := [c for c in rule["never_fail"] if c not in good]:
        reasons.append(f"must never fail: {', '.join(lost)}")
    return reasons


def report(old: dict, new: dict, reasons: list[str]) -> str:
    total = len(new["passed"])
    lines = [
        f"## Prompt gate: {'BLOCK' if reasons else 'ALLOW'}",
        "",
        *[f"- {r}" for r in reasons],
        f"- solid questions: {len(solid(old))} -> {len(solid(new))} of {total}",
        "",
        "| Change | Question | Before | After |",
        "|---|---|---|---|",
    ]
    for kind, ids in compare(old, new).items():
        for cid in ids:
            a, b = old["passed"][cid], new["passed"][cid]
            row = f"{sum(a)} of {len(a)} | {sum(b)} of {len(b)}"
            lines.append(f"| {kind} | {cid} | {row} |")
    return "\n".join(lines)


def read(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def release(baseline: str, prompt: str) -> int:
    """Is the prompt we are about to ship the one that was measured?"""
    live = hashlib.sha256(Path(prompt).read_bytes()).hexdigest()
    if live != read(baseline)["prompt"]:
        print(f"BLOCK: {prompt} is not the prompt that {baseline} measured")
        return 1
    print("ALLOW: the measured prompt is the one being released")
    return 0


def main(args: list[str]) -> int:
    try:
        if args[0] == "--release":
            return release(args[1], args[2])
        old, new = read(args[0]), read(args[1])
        rule = read(os.environ.get("GATE_RULE", str(HERE / "gate.json")))
        if differs := not_comparable(old, new):
            print(f"CANNOT JUDGE: the exams differ in {', '.join(differs)}")
            return 2
        reasons = reasons_to_block(old, new, rule)
        text = report(old, new, reasons)
    except (OSError, ValueError, KeyError, IndexError) as err:
        print(f"CANNOT JUDGE: {type(err).__name__}: {err}")
        return 2
    print(text)
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as file:
            file.write(text + "\n")
    return 1 if reasons else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
