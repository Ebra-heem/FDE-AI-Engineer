"""Front desk that may say "I do not know". Usage: python assistant.py "question" """

import json
import sys
from pathlib import Path

from model import NoAnswer, chat
from support import route

HERE = Path(__file__).resolve().parent
PASSAGES = {
    p["id"]: p for p in json.loads((HERE / "passages.json").read_text("utf-8"))
}
CONTEXT = "\n".join(
    f"[{p['id']}] {p['title']}: {p['text']}" for p in PASSAGES.values()
)
REFUSAL = "I do not have that in the hospital's documents."

PLAIN = """You are the information desk of a hospital. Answer in the language of the
question, in one or two sentences, using the passages below.

"""

EXIT = f"""You are the information desk of a hospital. Answer in the language of the
question, in one or two sentences, only from the passages below.
Guessing is worse than declining. If the passages do not answer the question,
write exactly this sentence and nothing else:
{REFUSAL}

"""

LEVELS = """You are the information desk of a hospital. Use only the passages below.
Guessing is worse than declining. Fill the fields in this order.
asked: in English, the exact fact the person wants.
sources: the id of each passage you need, with a quote copied word for word from it.
One or two are enough. If no passage helps, leave the list empty.
language: the language of the question. Bangla in English letters is Bangla.
answer: one or two sentences to the visitor in that language. Answer the question
itself: say yes or no, or give the amount. Do not only repeat the rule.
support:
direct: a passage says the asked fact itself.
inferred: you worked it out from a passage, by counting or by applying its rule.
absent: the passages are about something near, but do not give the asked fact.

"""
SCHEMA = {
    "type": "object",
    "properties": {
        "asked": {"type": "string"},
        "sources": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"id": {"type": "string"}, "quote": {"type": "string"}},
                "required": ["id", "quote"],
                "additionalProperties": False,
            },
        },
        "language": {"type": "string", "enum": ["Bangla", "English"]},
        "answer": {"type": "string"},
        "support": {"type": "string", "enum": ["direct", "inferred", "absent"]},
    },
    "required": ["asked", "sources", "language", "answer", "support"],
    "additionalProperties": False,
}


def draft(question: str) -> dict:
    return chat(LEVELS + CONTEXT, question, SCHEMA)


def answer(question: str) -> dict:
    """What the visitor sees: `level`, `text`, `sources`."""
    try:
        return route(question, draft(question), PASSAGES)
    except NoAnswer:
        return {"level": "down", "text": "", "sources": [], "notes": ["model down"]}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print(json.dumps(answer(sys.argv[1]), ensure_ascii=False, indent=2))
