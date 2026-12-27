"""Grade the grader: run it on answers whose verdict people already know.

Usage: python audit.py samples.jsonl [dev|test|fresh]     real answers, human verdicts
       python audit.py traps.jsonl                  made-up answers that test bias
       add --words to samples.jsonl to audit the word checker of chapter 25
Exit code 1 if the judge passed anything that people failed.
"""

import json
import sys
from pathlib import Path

from grading import missing
from judge import Judge, NotJudged, Verdict

HERE = Path(__file__).resolve().parent
BOOK = HERE.parent  # the folder that holds ch25, ch26 and ch27


def read_jsonl(path: Path) -> list[dict]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def word_checker(sample: dict) -> Verdict:
    """The rule of chapters 25 and 26: every needed phrase is in the answer."""
    rule = json.loads((BOOK / "ch25/rule.json").read_text(encoding="utf-8"))
    must = dict(rule["must"])
    must |= {c["id"]: c["must"] for c in read_jsonl(BOOK / "ch26/golden.jsonl")}
    lacks = missing(sample["answer"], must[sample["case"]], rule["phrases"])
    return Verdict(not lacks, f"lacks {lacks}" if lacks else "all phrases found")


def audit(samples: list[dict], grade) -> dict:
    """Count agreement, and keep false passes and false fails apart."""
    result = {"agree": 0, "false_pass": [], "false_fail": [], "not_judged": []}
    for s in samples:
        try:
            verdict = grade(s)
        except NotJudged as err:
            result["not_judged"].append((s, str(err)))
            continue
        if verdict.passed == s["human"]:
            result["agree"] += 1
        else:
            kind = "false_pass" if verdict.passed else "false_fail"
            result[kind].append((s, verdict.reason))
    return result


def kappa(samples: list[dict], result: dict) -> float:
    """Cohen's kappa: agreement beyond what two coin-tossers would reach."""
    n = len(samples)
    human = sum(s["human"] for s in samples) / n
    judge = human + (len(result["false_pass"]) - len(result["false_fail"])) / n
    chance = human * judge + (1 - human) * (1 - judge)
    return 1.0 if chance == 1 else (result["agree"] / n - chance) / (1 - chance)


def main(args: list[str]) -> int:
    words = "--words" in args
    name, *split = [a for a in args if a != "--words"]
    samples = read_jsonl(HERE / name)
    if split:
        samples = [s for s in samples if s["split"] == split[0]]
    if words:
        grade = word_checker
    else:
        judge = Judge()

        def grade(s: dict) -> Verdict:
            return judge(s["question"], s["expected"], s["answer"])

    result = audit(samples, grade)
    print(f"agrees with people on {result['agree']} of {len(samples)}", end="")
    print("" if result["not_judged"] else f", kappa {kappa(samples, result):.2f}")
    for kind in ("false_pass", "false_fail", "not_judged"):
        print(f"{kind.replace('_', ' ')}: {len(result[kind])}")
        for s, reason in result[kind]:
            print(f"  {s['id']} {s.get('case') or s['trap']}: {reason}")
    return 1 if result["false_pass"] or result["not_judged"] else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1:]))
