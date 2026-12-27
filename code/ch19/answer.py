"""The same questions, asked by three people, answered with sources.

Usage: python answer.py P-01 P-02 P-08
"""
import sys

from caller import Directory
from campus import read_jsonl
from embedder import from_environment
from grounding import grounded_answer
from llm_client import LLMClient
from secure_store import connect_reader, search


def main(argv: list[str]) -> int:
    cases = {case["id"]: case["question"] for case in read_jsonl("questions.jsonl")}
    if len(argv) < 2 or not set(argv[1:]) <= cases.keys():
        print(__doc__, file=sys.stderr)
        return 2
    embedder, client = from_environment(), LLMClient(timeout=600)
    directory = Directory("people.json")
    with connect_reader() as db:
        for case in argv[1:]:
            print(f"\n{cases[case]}")
            for user in ("rafi", "tahmina", "habib"):
                hits = search(db, directory.caller(user), cases[case], embedder)
                result = grounded_answer(client, cases[case], hits)
                sources = ", ".join(c.id for c in result.citations)
                mark = f"[{sources}]" if sources else ""
                print(f"  {user:<8} {result.status:<10} {result.answer} {mark}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
