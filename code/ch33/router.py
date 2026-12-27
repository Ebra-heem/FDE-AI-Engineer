"""Small model or large model? A short question to the small one decides."""

import json

ROUTER = """You sort questions for a courier company's help desk. Do not answer them.
easy: one rule or one fact answers it.
hard: it needs a calculation, two or more rules together, a comparison, or a decision
about an unusual case.
When you are not sure, say hard."""
SCHEMA = {
    "type": "object",
    "properties": {"level": {"type": "string", "enum": ["easy", "hard"]}},
    "required": ["level"],
    "additionalProperties": False,
}


def pick(question: str, ask) -> str:
    """`ask(name, system, user, max_output, schema)` returns a Reply."""
    try:
        reply = ask("small", ROUTER, question, 20, SCHEMA)
        return "small" if json.loads(reply.text)["level"] == "easy" else "large"
    except (ValueError, KeyError):
        return "large"  # a broken label is a "not sure"
