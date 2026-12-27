"""The same nightly report for 8 days, once by the chain and once by the agent.

Usage: python compare.py runs.jsonl
"""
import json
import os
import sys
import time
from collections import Counter

import openai

import nightly
from agent import SYSTEM, run_agent
from courier import DAYS, day_counts, open_courier
from llm_client import LLMClient

TASK = f"""Write the nightly report for {{day}}. Count delivered and failed parcels, failed parcels
per hub, and failed parcels per reason. Decide the reason of each failure from the rider's note.
{nightly.GUIDE}
Reply with one JSON object only:
{{{{"delivered": 0, "failed": 0, "failed_by_hub": {{{{"Dhaka": 0, ...}}}}, "failed_by_reason": {{{{"refused": 0, ...}}}}}}}}"""


def truth_for(db, reasons: dict[str, str], day: str) -> dict:
    counts = day_counts(db, day)
    return {"delivered": sum(c["delivered"] for c in counts.values()),
            "failed": sum(c["failed"] for c in counts.values()),
            "failed_by_hub": {hub: c["failed"] for hub, c in counts.items()},
            "failed_by_reason": dict(Counter(
                reasons[f["parcel_id"]] for f in nightly.failures(db, day)))}


def grade(answer: dict, truth: dict) -> dict[str, bool]:
    def same(field: str) -> bool:
        a, b = answer.get(field), truth[field]
        if isinstance(b, int):
            return a == b
        return isinstance(a, dict) and {k: v for k, v in a.items() if v} == {
            k: v for k, v in b.items() if v}
    return {field: same(field) for field in truth}


def parse(text: str) -> dict:
    match = nightly.FENCE.match(text)
    try:
        answer = json.loads(match[1] if match else text)
    except ValueError:
        return {}
    return answer if isinstance(answer, dict) else {}


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    db, reasons = open_courier()
    client, raw = LLMClient(timeout=600), openai.OpenAI(timeout=600)
    rows = []
    with open(argv[1], "w", encoding="utf-8") as file:
        for day in DAYS:
            truth, started = truth_for(db, reasons, day), time.monotonic()
            answer, reply = nightly.report(db, client, day)
            rows.append({"way": "chain", "day": day, "steps": 1 if reply else 0,
                         "tokens": reply.input_tokens + reply.output_tokens if reply else 0,
                         "seconds": time.monotonic() - started, "answer": answer})
            run = run_agent(raw, os.environ["MODEL"], db, TASK.format(day=day),
                            SYSTEM.rsplit("\n", 1)[0], max_seconds=600)
            rows.append({"way": "agent", "day": day, "steps": run.steps, "tokens": run.tokens,
                         "seconds": run.seconds, "answer": parse(run.text), "text": run.text,
                         "stopped_by": run.stopped_by, "calls": run.calls})
            for row in rows[-2:]:
                row |= {"truth": truth, "right": grade(row["answer"], truth)}
                file.write(json.dumps(row, ensure_ascii=False) + "\n")
            file.flush()
    fields = ("delivered", "failed", "failed_by_hub", "failed_by_reason")
    print(f"{'':<26} {'chain':>7} {'agent':>7}")
    for field in fields:
        print(f"{field + ' correct':<26}" + "".join(
            f" {sum(r['right'][field] for r in rows if r['way'] == way):>2} of {len(DAYS)}"
            for way in ("chain", "agent")))
    for field in ("steps", "tokens", "seconds"):
        print(f"{'average ' + field:<26}" + "".join(
            f" {sum(r[field] for r in rows if r['way'] == way) / len(DAYS):>7.1f}"
            for way in ("chain", "agent")))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
