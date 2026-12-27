"""Find missing or vague parts of a problem statement.

Usage: python3 problem_check.py admission_problem.json
Exit codes: 0 = complete, 1 = gaps found, 2 = file could not be read
"""
import json
import sys
from pathlib import Path

REQUIRED_TEXT = {
    "problem": "what the problem is",
    "affected_role": "who suffers from it",
    "current_process": "how the work is done today",
    "data_location": "where the data lives",
    "data_owner": "who can grant access to the data",
    "data_leaving_network": "which data leaves the network",
    "why_not_simple_rule": "why a rule or form is not enough",
    "handoff_owner": "who runs the system after handoff",
}


def is_number(value):
    # In Python True and False are also int, so exclude them explicitly
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def find_gaps(statement):
    """Return a list of gaps; an empty list means the structure is complete."""
    if not isinstance(statement, dict):
        return ["top level must be a JSON object"]

    gaps = []
    for key, meaning in REQUIRED_TEXT.items():
        value = statement.get(key)
        if not isinstance(value, str) or not value.strip():
            gaps.append(f"{key}: missing ({meaning})")

    metric = statement.get("success_metric")
    if not isinstance(metric, dict):
        gaps.append("success_metric: missing")
        return gaps

    for key in ("name", "unit", "how_measured"):
        value = metric.get(key)
        if not isinstance(value, str) or not value.strip():
            gaps.append(f"success_metric.{key}: missing")

    baseline, target = metric.get("baseline"), metric.get("target")
    direction = metric.get("direction")
    if direction not in ("lower", "higher"):
        gaps.append("success_metric.direction: must be lower or higher")
    if not is_number(baseline):
        gaps.append("success_metric.baseline: must be a number")
    if not is_number(target):
        gaps.append("success_metric.target: must be a number")

    if is_number(baseline) and is_number(target):
        if direction == "lower" and target >= baseline:
            gaps.append("success_metric: target must be below baseline")
        if direction == "higher" and target <= baseline:
            gaps.append("success_metric: target must be above baseline")
    return gaps


def main(argv):
    if len(argv) != 2:
        print("Usage: python3 problem_check.py <file.json>", file=sys.stderr)
        return 2
    try:
        statement = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as err:
        print(f"Could not read file: {err}", file=sys.stderr)
        return 2

    gaps = find_gaps(statement)
    if not gaps:
        print("Structure is complete. Now verify the facts with the customer.")
        return 0
    print(f"{len(gaps)} gap(s) found:")
    for gap in gaps:
        print(f"- {gap}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
