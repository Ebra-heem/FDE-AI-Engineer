"""Project 3: pay correct refunds once, with as few model calls as possible."""
import json

from desk import ORDERS, REASONS


def handle(message: dict, ask, ledger, done: dict, limit: int = 5000) -> dict:
    """Handle one message {"id", "customer", "text"} and return {"status", "order_id", "amount"}.

    ask(messages) sends a message list to the model and returns its text. We want this JSON:
        {"order_id": "SD-10233", "reason": "damaged", "quote": "words copied from the text"}
    `done` maps message id -> result, and it survives between calls.

    Statuses:
      refunded          paid now; amount comes from ORDERS, never from the model or the customer
      already_refunded  this order was paid before; nothing is paid
      ask_customer      the text holds no order number (SD- and 5 digits)
      needs_human       a bad reply twice, someone else's or an unknown order, or amount > limit
    For every status except refunded, amount is 0. order_id is None when we have no checked one.
    """
    raise NotImplementedError


def trim(history: list[dict], budget: int, count) -> list[dict]:
    """Keep the system message and the newest turns within `budget` tokens.

    count(message) gives the tokens of one message. A turn starts at a user message and
    holds everything up to the next user message (tool calls and their results too).
    Never cut a turn in half. Always keep the newest turn, even when it is over the budget.
    """
    raise NotImplementedError
