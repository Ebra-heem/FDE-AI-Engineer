"""Ask the handbook one question, or hold a short conversation.

Usage: python ask.py "When does the library close?" ["and on Friday?" ...]
Environment: DATABASE_URL, EMBED_MODEL, MODEL, OPENAI_API_KEY, OPENAI_BASE_URL
"""
import logging
import sys

from embedder import from_environment
from llm_client import LLMClient
from rag import answer, trace_log
from store import connect, search

TOP_K = 4
MESSAGES = {
    "not_found": "I could not find this in the handbook. Please ask the registrar's office.",
    "unsupported": "I am not sure about the answer. Please read the passages below.",
    "failed": "The assistant is not available. These passages may help.",
}


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    trace_log.addHandler(logging.FileHandler("traces.jsonl", encoding="utf-8"))
    trace_log.setLevel(logging.INFO)
    embedder, client, history = from_environment(), LLMClient(), []
    with connect() as db:
        for question in argv[1:]:
            result = answer(client, lambda q: search(db, q, embedder, k=TOP_K), question, history)
            shown = result.text or MESSAGES[result.status]
            print(f"> {question}\n[{result.status}] {shown}")
            if result.status != "not_found":
                for hit in result.passages:
                    print(f"   {hit.id} ({hit.score:.2f}) {hit.body}")
            print(f"   trace {result.trace_id}\n")
            history += [{"role": "user", "content": question},
                        {"role": "assistant", "content": shown}]
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
