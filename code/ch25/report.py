"""Grade saved answers against the agreement and report to the customer.

Usage: python report.py v2 [v1]       the second name is the run to compare with
Exit code: 0 pass mark met, 1 not met, 2 the measurement itself is not valid
"""

import json
import sys
from collections import defaultdict

from agreement import HERE, AgreementBroken, check
from grading import interval, missing
from run_eval import read_jsonl


class NotMeasured(Exception):
    """Answers are missing or failed, so there is no score to report."""


def grade(version: str) -> dict[str, list[list[str]]]:
    """Question id -> for each run, what the answer lacked (empty = passed)."""
    agreed = check()
    sealed = agreed["files"]["questions.jsonl"][:12]
    rule = json.loads((HERE / "rule.json").read_text(encoding="utf-8"))
    runs = json.loads((HERE / "pass_mark.json").read_text())["runs"]
    result = defaultdict(list)
    for row in read_jsonl(HERE / "runs" / f"{version}.jsonl"):
        if row["error"]:
            raise NotMeasured(f"{version} {row['id']}: {row['error']}")
        if row["questions"] != sealed:
            raise NotMeasured(f"{version} answered another set of questions")
        must = rule["must"][row["id"]]
        result[row["id"]].append(missing(row["answer"], must, rule["phrases"]))
    if any(len(result[q]) != runs for q in rule["must"]):
        raise NotMeasured(f"{version}: not every question has {runs} answers")
    return dict(result)


def passed(result: dict) -> set[str]:
    return {q for q, runs in result.items() if not any(runs)}


def main(version: str, before: str | None = None) -> int:
    questions = {q["id"]: q for q in read_jsonl(HERE / "questions.jsonl")}
    mark = json.loads((HERE / "pass_mark.json").read_text())
    result = grade(version)
    good = passed(result)
    low, high = interval(len(good), len(questions))
    rate, total = len(good) / len(questions), len(questions)
    print(f"{version}, agreement {check()['version']}")
    print(f"  passed {len(good)} of {total} ({rate:.0%})")
    print(f"  95% interval {low:.0%} to {high:.0%}, pass mark {mark['overall']:.0%}")
    ok = rate >= mark["overall"]
    for group in dict.fromkeys(q["group"] for q in questions.values()):
        ids = {i for i, q in questions.items() if q["group"] == group}
        need = mark["groups"].get(group)
        ok = ok and (need is None or len(ids & good) / len(ids) >= need)
        note = f"  (must be {need:.0%})" if need is not None else ""
        print(f"  {group:<7}{len(ids & good)} of {len(ids)}{note}")
    if before:
        old = passed(grade(before))
        print(
            f"  since {before}: fixed {sorted(good - old)}, broken {sorted(old - good)}"
        )
    print("PASS MARK MET" if ok else "PASS MARK NOT MET")
    for qid in sorted(set(questions) - good):
        bad = [r for r in result[qid] if r]
        lacks = ", ".join(sorted({m for r in bad for m in r}))
        print(f"  {qid} failed {len(bad)} of {len(result[qid])} runs, lacks {lacks}")
        print(f"       {questions[qid]['question']}")
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    try:
        sys.exit(main(*sys.argv[1:]))
    except (AgreementBroken, NotMeasured) as err:
        print(f"NO SCORE: {err}", file=sys.stderr)
        sys.exit(2)
