"""May this version go out? Usage: python gate.py results/new.jsonl

Exit code 0 yes, 1 no, 2 cannot judge. bar.json was agreed with the customer.
"""

import json
import sys
from pathlib import Path


def lines(path: str) -> list[dict]:
    return [json.loads(x) for x in Path(path).read_text("utf-8").splitlines() if x]


def decide(rows: list[dict], cases: list[dict], bar: dict) -> tuple[int, list[str]]:
    passed = {row["id"]: row["passed"] for row in rows}
    if missing := {case["id"] for case in cases} ^ passed.keys():
        return 2, [f"not the same questions: {', '.join(sorted(missing))}"]
    reasons = []
    rate = sum(passed.values()) / len(passed)
    if rate < bar["pass_rate"]:
        reasons.append(f"pass rate {rate:.0%}, the bar is {bar['pass_rate']:.0%}")
    critical = [c["id"] for c in cases if c.get("critical") and not passed[c["id"]]]
    if critical:
        reasons.append(f"must never fail: {', '.join(critical)}")
    if lost := [i for i in bar["passed_before"] if not passed.get(i, False)]:
        reasons.append(f"worked before, broken now: {', '.join(lost)}")
    return (1 if reasons else 0), reasons


def main(path: str) -> int:
    bar = json.loads(Path("bar.json").read_text("utf-8"))
    code, reasons = decide(lines(path), lines("golden.jsonl"), bar)
    print(("GO", "STOP", "CANNOT JUDGE")[code], *reasons, sep="\n- ")
    return code


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
