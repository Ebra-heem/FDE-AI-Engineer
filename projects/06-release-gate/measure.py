"""Compare the average score, three runs of everything, and your gate."""
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import pick  # noqa: E402

work = pick.load(HERE)
from exam import Assistant, questions  # noqa: E402


def main():
    exam, live = questions(), Assistant()
    baseline = {q["id"]: work.passed(live.ask("v1", q["id"]), q["must"]) for q in exam}
    print(f"live version v1: {sum(baseline.values())}/{len(exam)}")
    print(f"{'':4}{'score':>7}{'score says':>12}{'gate says':>11}{'calls: all x3':>15}{'yours':>7}")
    for version in ("v2", "v3"):
        once = Assistant()
        score = sum(work.passed(once.ask(version, q["id"]), q["must"]) for q in exam)
        assistant = Assistant()
        result = work.gate(exam, baseline, lambda qid: assistant.ask(version, qid), {})
        print(f"{version:4}{score:4}/{len(exam)}{'ship' if score >= sum(baseline.values()) else 'block':>12}"
              f"{'ship' if result['ship'] else 'block':>11}{3 * len(exam):15}{len(assistant.calls):7}")


if __name__ == "__main__":
    main()
