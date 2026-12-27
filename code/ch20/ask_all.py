"""Ask the agent every open question and keep the full record. Grade the answers by reading.

Usage: python ask_all.py answers.jsonl [max_steps]
"""
import json
import os
import sys
from pathlib import Path

import openai

from agent import MAX_STEPS, run_agent
from courier import open_courier


def main(argv: list[str]) -> int:
    if len(argv) not in (2, 3):
        print(__doc__, file=sys.stderr)
        return 2
    db, client = open_courier()[0], openai.OpenAI(timeout=600)
    limit = int(argv[2]) if len(argv) == 3 else MAX_STEPS
    cases = [json.loads(line) for line in
             Path(__file__).with_name("questions.jsonl").read_text(encoding="utf-8").splitlines()]
    with open(argv[1], "w", encoding="utf-8") as file:
        for case in cases:
            run = run_agent(client, os.environ["MODEL"], db, case["question"],
                            max_steps=limit, max_seconds=600)
            file.write(json.dumps({**case, **vars(run)}, ensure_ascii=False) + "\n")
            file.flush()
            print(f"{case['id']} steps={run.steps} tools={len(run.calls)} tokens={run.tokens:>5}"
                  f" {run.stopped_by:<9} {run.text}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
