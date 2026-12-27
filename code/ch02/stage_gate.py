"""Check whether an engagement may move to its next stage.

Usage: python3 stage_gate.py engagement.json
Exit codes: 0 = claimed stage is allowed, 1 = blocked, 2 = invalid input
"""
import json
import sys
from pathlib import Path

STAGES = ("discovery", "prototype", "pilot", "hardening_handoff")

# Every listed item is a piece of written evidence, not an opinion.
REQUIRED = {
    "discovery": ("problem", "affected_role", "data_location", "sponsor_approval"),
    "prototype": ("customer_data_used", "useful_to_user", "demo_record"),
    "pilot": ("active_users", "question_count", "worst_failures", "report"),
    "hardening_handoff": (
        "named_owner", "runbook", "spending_limit",
        "unaided_operation", "incident_drill",
    ),
}


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_present(value):
    if isinstance(value, bool):
        return value
    if is_number(value):
        return value > 0
    if isinstance(value, str):
        return bool(value.strip())
    return isinstance(value, list) and bool(value)


def metric_gaps(metrics, results=None):
    """Check metric definitions; when results are given, check targets too."""
    if not isinstance(metrics, list) or not metrics:
        return ["success_metrics: at least one numeric target is required"]
    gaps = []
    for metric in metrics:
        name = metric.get("name", "unnamed")
        target, direction = metric.get("target"), metric.get("direction")
        if not is_number(metric.get("baseline")) or not is_number(target):
            gaps.append(f"{name}: baseline and target must be numbers")
            continue
        if direction not in ("lower", "higher"):
            gaps.append(f"{name}: direction must be lower or higher")
            continue
        if results is None:
            continue
        actual = results.get(name)
        if not is_number(actual):
            gaps.append(f"{name}: no pilot result")
        elif (actual > target) if direction == "lower" else (actual < target):
            gaps.append(f"{name}: target {target}, actual {actual}")
    return gaps


def stage_gaps(engagement, stage):
    evidence = engagement.get("evidence", {}).get(stage, {})
    gaps = [f"missing evidence: {key}" for key in REQUIRED[stage]
            if not is_present(evidence.get(key))]
    if stage == "discovery":
        gaps += metric_gaps(engagement.get("success_metrics"))
    if stage == "pilot":
        gaps += metric_gaps(engagement.get("success_metrics"),
                            evidence.get("results", {}))
    return gaps


def check(engagement):
    """Return (allowed, lines). All stages before the claimed one must pass."""
    claimed = engagement.get("claimed_stage")
    if claimed not in STAGES:
        raise ValueError(f"claimed_stage must be one of {', '.join(STAGES)}")
    allowed, lines = True, []
    for stage in STAGES[:STAGES.index(claimed)]:
        gaps = stage_gaps(engagement, stage)
        lines.append(f"[{'BLOCKED' if gaps else 'PASSED'}] {stage}")
        lines += [f"  - {gap}" for gap in gaps]
        allowed = allowed and not gaps
    return allowed, lines


def main(argv):
    if len(argv) != 2:
        print("Usage: python3 stage_gate.py <engagement.json>", file=sys.stderr)
        return 2
    try:
        engagement = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        allowed, lines = check(engagement)
    except (OSError, ValueError, AttributeError, TypeError) as err:
        print(f"Invalid input: {err}", file=sys.stderr)
        return 2
    print("\n".join(lines) if lines else "No earlier stage to check.")
    stage = engagement["claimed_stage"]
    print(f"Decision: {'may enter' if allowed else 'do not enter'} {stage}")
    return 0 if allowed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
