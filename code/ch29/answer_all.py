"""Answer every golden question from the saved passages, once.

Usage: python answer_all.py rerank      reads hits-rerank.jsonl
Environment: OPENAI_API_KEY, MODEL, and optionally OPENAI_BASE_URL.
"""

import json
import sys

from llm_client import LLMClient, LLMError
from search_score import BOOK, HERE, read_jsonl

PROMPT = BOOK / "ch26" / "prompt_v4.txt"


def passages(ids: list[str], texts: dict[str, str]) -> str:
    return "\n".join(f"[{pid}] {texts[pid]}" for pid in ids)


def main(name: str) -> int:
    texts = {n["id"]: n["text"] for n in read_jsonl(BOOK / "ch26/handbook.jsonl")}
    asked = {c["id"]: c["question"] for c in read_jsonl(BOOK / "ch26/golden.jsonl")}
    prompt, client = PROMPT.read_text(encoding="utf-8"), LLMClient(timeout=120)
    rows = []
    for row in read_jsonl(HERE / f"hits-{name}.jsonl"):
        system = prompt + passages(row["hits"], texts)
        try:
            reply = client.ask(asked[row["id"]], system=system)
        except LLMError as err:
            print(f"stopped at {row['id']}: {err}. Nothing was saved.")
            return 2
        rows.append(row | {"answer": reply.text})
    with (HERE / f"answers-{name}.jsonl").open("w", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
