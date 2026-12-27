"""Send each request down the cheapest path that can serve it.

Usage: python router.py "DJ-1042 এখন কোথায়?"
"""
import json
import os
import re
import sys

import openai

import nightly
from agent import run_agent
from courier import DAYS, open_courier, parcel
from llm_client import LLMClient

DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
PARCEL = re.compile(r"\bDJ-\d{4}\b")
WHERE = re.compile("where|status|kothay|কোথা|অবস্থা", re.IGNORECASE)
REPORT = re.compile(r"^(?:nightly )?report (\d{4}-\d{2}-\d{2})$", re.IGNORECASE)


def route(question: str) -> tuple[str, str]:
    """Return the path and what it needs. Only clear cases skip the agent."""
    text = question.translate(DIGITS).strip()
    if match := REPORT.match(text):
        return "chain", match[1]
    parcels = set(PARCEL.findall(text))
    if len(parcels) == 1 and WHERE.search(text):
        return "lookup", parcels.pop()
    return "agent", question


def serve(db, question: str) -> str:
    path, value = route(question)
    if path == "lookup":
        found = parcel(db, value)
        return (f"{value}: {found['status']} on {found['day']}, {found['hub']} hub" if found
                else f"{value}: no such parcel")
    if path == "chain":
        if value not in DAYS:
            return f"no data for {value}"
        return json.dumps(nightly.report(db, LLMClient(timeout=600), value)[0])
    run = run_agent(openai.OpenAI(timeout=600), os.environ["MODEL"], db, value, max_seconds=600)
    return run.text or f"Stopped without an answer ({run.stopped_by}). Please ask a colleague."


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    print(f"[{route(argv[1])[0]}] {serve(open_courier()[0], argv[1])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
