"""Ask every question, keep each reply, and count what the checks decided.

Usage: python measure.py ../ch14/handbook.jsonl ../ch14/questions.jsonl replies.jsonl [prompt.txt]
"""
import json
import sys
from collections import Counter
from pathlib import Path

from campus import read_jsonl
from embedder import from_environment
from grounding import PROMPT, check
from llm_client import LLMClient
from rag import augment
from store import Hit


def main(argv: list[str]) -> int:
    if len(argv) not in (4, 5):
        print(__doc__, file=sys.stderr)
        return 2
    prompt = Path(argv[4]).read_text(encoding="utf-8") if len(argv) == 5 else PROMPT
    items, embedder = read_jsonl(argv[1]), from_environment()
    vectors, client = embedder.embed([item["text"] for item in items]), LLMClient(timeout=600)
    table: Counter = Counter()
    with open(argv[3], "w", encoding="utf-8") as file:
        for case in read_jsonl(argv[2]):
            scores = vectors @ embedder.embed([case["question"]])[0]
            hits = [Hit(items[i]["id"], float(scores[i]), items[i]["text"])
                    for i in (-scores).argsort()[:4]]
            reply = client.ask(augment(case["question"], hits), prompt)
            result = check(reply.text, case["question"], hits)
            group = ("no answer exists" if not case["answers"] else "right passage sent"
                     if {h.id for h in hits} & set(case["answers"]) else "right passage missed")
            table[group, result.status] += 1
            file.write(json.dumps({"id": case["id"], "group": group, "question": case["question"],
                                   "sent": [h.id for h in hits], "reply": reply.text,
                                   "status": result.status, "problems": result.problems,
                                   "seconds": round(reply.seconds, 1)}, ensure_ascii=False) + "\n")
            file.flush()
    print(f"{'group':<22} {'answered':>8} {'not_found':>9} {'unsupported':>11}")
    for group in ("right passage sent", "right passage missed", "no answer exists"):
        print(f"{group:<22} {table[group, 'answered']:>8} {table[group, 'not_found']:>9}"
              f" {table[group, 'unsupported']:>11}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
