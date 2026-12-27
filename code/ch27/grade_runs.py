"""Grade the saved answers of chapter 26 with the judge.

Usage: python grade_runs.py v4-tune      reads ../ch26/runs/v4-tune.jsonl
"""

import hashlib
import json
import sys

from audit import BOOK, HERE, read_jsonl, word_checker
from judge import Judge

GOLDEN = BOOK / "ch26"
CACHE = HERE / "verdicts.jsonl"


def key(judge: Judge, case: dict, answer: str) -> str:
    """A verdict is reused only if the model, rubric, reference and answer match."""
    parts = [judge.model, judge.rubric, case["question"], case["expected"], answer]
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:16]


def main(name: str) -> None:
    cases = {c["id"]: c for c in read_jsonl(GOLDEN / "golden.jsonl")}
    known = {}
    if CACHE.exists():
        known = {v["key"]: v for v in read_jsonl(CACHE)}
    judge, result, differ = Judge(), {}, []
    for row in read_jsonl(GOLDEN / "runs" / f"{name}.jsonl"):
        case = cases[row["id"]]
        k = key(judge, case, row["answer"])
        if k not in known:
            v = judge(case["question"], case["expected"], row["answer"])
            known[k] = {
                "key": k,
                "id": row["id"],
                "passed": v.passed,
                "reason": v.reason,
            }
            with CACHE.open("a", encoding="utf-8") as file:
                file.write(json.dumps(known[k], ensure_ascii=False) + "\n")
        ok = known[k]["passed"]
        result.setdefault(row["id"], []).append(ok)
        words = word_checker({"case": row["id"], "answer": row["answer"]}).passed
        if words != ok:
            differ.append((row, ok, known[k]["reason"]))
    good = [cid for cid, runs in result.items() if all(runs)]
    print(f"{name}: {len(good)} of {len(result)} passed every run")
    for cid, runs in result.items():
        if not all(runs):
            print(f"  {cid} {sum(runs)} of {len(runs)}  {cases[cid]['question']}")
    print(f"judge and word checker differ on {len(differ)} answers; read these:")
    for row, ok, reason in differ:
        print(
            f"  {row['id']} run {row['run']} judge {'PASS' if ok else 'FAIL'}: {reason}"
        )
        print(f"    {row['answer']}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
