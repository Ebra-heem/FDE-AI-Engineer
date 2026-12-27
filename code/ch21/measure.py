"""Run every case under one condition, and compare the refunds with what the policy says.

Usage: python measure.py <condition> runs.jsonl
First version: normal, no-order, flaky, down, down-vague, busy, busy-no-guard
With a retry in code and explained choices: better, better-flaky
"""
import json
import os
import sys
from pathlib import Path

import openai

from desk import Desk
from investigator import SYSTEM, Limits, Runs, advance, decide, message_for, start
from support import Courier, open_shop

LIMITS = Limits(seconds=900)  # our test machine is slow
FREE = Limits(seconds=900, same_call=99)
NO_ORDER = "\n".join(line.replace(
    " Work in this order: the order, then the parcel, then the rule for the problem.", "")
    for line in SYSTEM.splitlines())
CONDITIONS = {  # failing courier requests, clear error texts, system prompt, limits
    "normal": (0, True, SYSTEM, LIMITS),
    "no-order": (0, True, NO_ORDER, LIMITS),
    "flaky": (1, True, SYSTEM, LIMITS),
    "down": (999, True, SYSTEM, LIMITS),
    "down-vague": (999, False, SYSTEM, LIMITS),
    "busy": (0, True, SYSTEM, LIMITS),
    "busy-no-guard": (0, True, SYSTEM, FREE),
    "better": (0, True, SYSTEM, LIMITS),
    "better-flaky": (1, True, SYSTEM, LIMITS)}


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[1] not in CONDITIONS:
        print(__doc__, file=sys.stderr)
        return 2
    fail_first, clear, system, limits = CONDITIONS[argv[1]]
    better = argv[1].startswith("better")
    client, model = openai.OpenAI(timeout=600), os.environ["MODEL"]
    cases = [json.loads(line) for line in
             Path(__file__).with_name("cases.jsonl").read_text(encoding="utf-8").splitlines()]
    rows = []
    with open(argv[2], "w", encoding="utf-8") as file:
        for case in cases:
            db, courier = open_shop(), Courier(fail_first, busy=argv[1].startswith("busy"))
            desk, runs = Desk(
                db, "C-1", courier, 2 if better else 1, clear, explain_choices=better), Runs(db)
            run = start("C-1", case["question"], system)
            while True:
                advance(client, model, run, desk, runs, limits)
                if run.status != "waiting":
                    break
                decide(run, runs, db, "tester", approve=True)
            paid = {row["order_id"]: row["amount"] for row in db.execute("SELECT * FROM refunds")}
            rows.append({"id": case["id"], "question": case["question"], "status": run.status,
                         "stopped_by": run.stopped_by, "steps": run.steps, "tokens": run.tokens,
                         "seconds": round(run.seconds, 1), "calls": run.calls, "refunds": paid,
                         "right": paid == case["refunds"], "text": message_for(run, db),
                         "courier_requests": courier.requests})
            file.write(json.dumps(rows[-1], ensure_ascii=False) + "\n")
            file.flush()
    n = len(rows)
    print(f"{argv[1]:<20} refunds right {sum(r['right'] for r in rows):>2}/{n}"
          f"  answered {sum(r['status'] == 'answered' for r in rows):>2}/{n}"
          f"  steps avg {sum(r['steps'] for r in rows) / n:.1f} max {max(r['steps'] for r in rows)}"
          f"  tokens avg {sum(r['tokens'] for r in rows) / n:.0f}"
          f"  courier requests {sum(r['courier_requests'] for r in rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
