"""Compare the live release with a candidate on the regression set.

Usage:
  python replay.py support_reply --model NEW_MODEL
  python replay.py support_reply --prompt candidate.txt --runs 3
Exit codes: 0 = no case got worse, 1 = at least one got worse
"""
import argparse
import json
import re
import sys
from pathlib import Path

from llm_client import LLMClient, LLMError
from prompt_store import load, read_text

CASES = Path(__file__).with_name("regression_set.jsonl")
BANGLA = re.compile(r"[\u0980-\u09FF]")


def problems(case: dict, reply: str) -> list[str]:
    """Check one reply against the approved behaviour of its case."""
    if "exact" in case:
        return [] if reply.strip() == case["exact"] else [f"expected {case['exact']}"]
    found = []
    if bool(BANGLA.search(reply)) != (case["script"] == "bangla"):
        found.append(f"script is not {case['script']}")
    lower = reply.lower()
    found += [f"missing '{text}'" for text in case["must"] if text.lower() not in lower]
    found += [f"contains '{text}'" for text in case["never"] if text.lower() in lower]
    return found


def run(client, system: str, case: dict, runs: int) -> list[str]:
    """Return every distinct problem seen in `runs` tries."""
    found = []
    for _ in range(runs):
        try:
            reply = client.ask(case["message"], system=system)
            new = problems(case, reply.text) if reply.usable else ["no usable reply"]
        except LLMError as err:
            new = [f"call failed: {err.kind}"]
        found += [problem for problem in new if problem not in found]
    return found


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--model")
    parser.add_argument("--prompt", type=Path)
    parser.add_argument("--runs", type=int, default=1)
    args = parser.parse_args(argv)
    if args.runs < 1:
        parser.error("--runs must be at least 1")

    live = load(args.name)
    new_text = read_text(args.prompt) if args.prompt else live.text
    old, new = LLMClient(live.model), LLMClient(args.model or live.model)
    lines = CASES.read_text(encoding="utf-8").splitlines()
    cases = [json.loads(line) for line in lines if line.strip()]
    old_ok = new_ok = worse = 0
    for case in cases:
        before = run(old, live.text, case, args.runs)
        after = run(new, new_text, case, args.runs)
        old_ok += not before
        new_ok += not after
        if after and not before:
            worse += 1
            print(f"WORSE {case['id']} {'; '.join(after)}")
        elif before and not after:
            print(f"FIXED {case['id']}")
        elif after:
            print(f"STILL {case['id']} {'; '.join(after)}")
    print(f"live {old_ok}/{len(cases)}, candidate {new_ok}/{len(cases)}, worse {worse}")
    return 1 if worse else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
