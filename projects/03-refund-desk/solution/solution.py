"""Reference solution: free checks first, one repair, one key for each refund."""
import json
import re

from desk import ORDERS, REASONS

ORDER = re.compile(r"SD-\d{5}(?!\d)")
SYSTEM = (
    "Read the customer's message and reply with JSON only: "
    '{"order_id": "...", "reason": "...", "quote": "..."}. '
    f"reason is one of {', '.join(sorted(REASONS))}. "
    "Copy order_id and quote exactly from the message."
)


def _problem(reply: str, text: str) -> tuple[dict | None, str]:
    """The checked record, or None and what is wrong with the reply."""
    try:
        record = json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", reply.strip()))
    except json.JSONDecodeError as error:
        return None, f"not valid JSON: {error}"
    if not isinstance(record, dict) or not {"order_id", "reason", "quote"} <= record.keys():
        return None, "expected one object with order_id, reason and quote"
    if not all(isinstance(record[name], str) for name in ("order_id", "reason", "quote")):
        return None, "order_id, reason and quote must be strings"
    if record["order_id"] not in ORDER.findall(text):
        return None, "order_id is not in the message"
    if record["reason"] not in REASONS:
        return None, f"reason must be one of {', '.join(sorted(REASONS))}"
    if not record["quote"].strip() or record["quote"] not in text:
        return None, "quote is not copied from the message"
    return record, ""


def _read(text: str, ask) -> dict | None:
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]
    for _ in range(2):
        reply = ask(messages)
        record, problem = _problem(reply, text)
        if record:
            return record
        messages = messages + [{"role": "assistant", "content": reply},
                               {"role": "user", "content": f"Problem: {problem}. Send corrected JSON only."}]
    return None


def _decide(message: dict, ask, ledger, limit: int) -> dict:
    def result(status, order_id=None, amount=0):
        return {"status": status, "order_id": order_id, "amount": amount}

    if not ORDER.search(message["text"]):
        return result("ask_customer")
    record = _read(message["text"], ask)
    if record is None:
        return result("needs_human")
    order_id = record["order_id"]
    order = ORDERS.get(order_id)
    if order is None or order["customer"] != message["customer"]:
        return result("needs_human", order_id)
    if ledger.refunded(order_id):
        return result("already_refunded", order_id)
    if order["amount"] > limit:
        return result("needs_human", order_id)
    key = f"refund-{order_id}"  # the same for every try, so a repeat cannot pay twice
    try:
        ledger.pay(key, order_id, order["amount"])
    except TimeoutError:
        ledger.pay(key, order_id, order["amount"])
    return result("refunded", order_id, order["amount"])


def handle(message: dict, ask, ledger, done: dict, limit: int = 5000) -> dict:
    if message["id"] not in done:
        done[message["id"]] = _decide(message, ask, ledger, limit)
    return done[message["id"]]


def trim(history: list[dict], budget: int, count) -> list[dict]:
    start = 1 if history and history[0]["role"] == "system" else 0
    used = sum(count(message) for message in history[:start])
    keep_from = len(history)
    for index in range(len(history) - 1, start - 1, -1):  # newest first, one pass
        used += count(history[index])
        if used > budget and keep_from < len(history):
            break
        if history[index]["role"] == "user":
            keep_from = index
    return history[:start] + history[keep_from:]
