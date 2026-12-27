"""Courier help desk with a budget, a router and a cache.

Usage: python desk.py "question"
"""

import logging
import os
import sys
from pathlib import Path

import redis

from budget import Budget, OverBudget
from cache import Cache, cache_key, public
from model import NotSent, Reply, Unknown, chat
from money import cost, most, taka
from router import pick

HERE = Path(__file__).resolve().parent
RULES = (HERE / "rules.txt").read_text("utf-8")
PROMPT_VERSION, RULES_VERSION = "desk-3", "2026-12-20"
LIMITS = {"all": 3_000_000, "help_desk": 2_000_000}  # micro-dollars a day
BUSY = "The assistant has reached its limit for today. Please call 09600-000333."
DOWN = "The assistant is not working right now. Please call 09600-000333."
SYSTEM = """You are the help desk of the courier company Drutojan.
Answer in the language of the question, in one to three sentences, from the rules
below. If the rules do not answer it, say so and give the number 09600-000333.

"""
log = logging.getLogger("desk")


class Desk:
    def __init__(self, client: redis.Redis, call=chat):
        self.budget = Budget(client, LIMITS)
        self.cache = Cache(client, seconds=6 * 3600)
        self.call = call

    def ask(self, name: str, system: str, user: str, max_output: int, schema=None):
        """Every model call goes through here, so every call is paid for."""
        hold = self.budget.reserve("help_desk", most(name, system + user, max_output))
        try:
            reply: Reply = self.call(name, system, user, max_output, schema)
        except NotSent:
            self.budget.settle(hold, 0)
            raise
        # Unknown: the call may be on the bill, so the money stays reserved
        real = cost(name, reply.input, reply.output, reply.cached, reply.written)
        self.budget.settle(hold, real)
        log.info("model=%s micro=%d cached=%d", name, real, reply.cached)
        return reply

    def answer(self, question: str) -> dict:
        key = cache_key(question, prompt=PROMPT_VERSION, rules=RULES_VERSION)
        shared = public(question)
        if shared and (old := self.cache.get(key)):
            return {"text": old, "from": "cache"}
        try:
            name = pick(question, self.ask)
            reply = self.ask(name, SYSTEM + RULES, question, 300)
        except OverBudget:
            return {"text": BUSY, "from": "budget"}
        except (NotSent, Unknown) as err:
            log.error("model call failed: %s", err)
            return {"text": DOWN, "from": "error"}
        if shared:
            self.cache.put(key, reply.text)
        return {"text": reply.text, "from": name}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    logging.basicConfig(level=logging.WARNING, format="%(name)s %(message)s")
    logging.getLogger("desk").setLevel(logging.INFO)
    url = os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/0")
    desk = Desk(redis.Redis.from_url(url, decode_responses=True))
    result = desk.answer(sys.argv[1])
    print(f"[{result['from']}] {result['text']}")
    print(f"used today: {taka(desk.budget.used()):.2f} taka")
