"""Classify one customer message with a prompt, a strict parser and one retry."""
import re
from dataclasses import dataclass
from pathlib import Path

from llm_client import LLMClient

PROMPT = Path(__file__).with_name("prompts") / "classify_v1.txt"
CATEGORIES = ("delivery", "damaged", "wrong_item", "payment", "other")
MAX_CHARACTERS = 2000
LINE = re.compile(
    rf"category=({'|'.join(CATEGORIES)}); urgent=(yes|no); order_id=(SD-[0-9]{{5}}|none)")


@dataclass(frozen=True)
class Label:
    category: str
    urgent: bool
    order_id: str | None


class BadReply(ValueError):
    """The model's reply cannot be used."""


def parse(reply: str, message: str) -> Label:
    """Accept only the exact layout, and only an order id the customer wrote."""
    match = LINE.fullmatch(reply.strip())
    if not match:
        raise BadReply("reply does not match the layout")
    category, urgent, order_id = match.groups()
    if order_id != "none" and order_id not in message:
        raise BadReply("order_id is not in the message")
    return Label(category, urgent == "yes", None if order_id == "none" else order_id)


def classify(client: LLMClient, message: str) -> Label | None:
    """Return a label, or None when a person should read the message."""
    if not message.strip() or len(message) > MAX_CHARACTERS:
        return None  # no model call is needed to know this
    messages = [
        {"role": "system", "content": PROMPT.read_text(encoding="utf-8")},
        {"role": "user", "content": f"Message: {message}"},
    ]
    for _ in range(2):  # the first try and one repair
        reply = client.chat(messages)
        if not reply.usable:
            return None
        try:
            return parse(reply.text, message)
        except BadReply as err:
            messages += [
                {"role": "assistant", "content": reply.text},
                {"role": "user", "content": f"Invalid: {err}. Reply with the one line only."},
            ]
    return None
