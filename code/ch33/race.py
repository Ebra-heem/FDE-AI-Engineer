"""40 workers, one small budget. Usage: python race.py  (needs Redis, no model)"""

import os
import time
from concurrent.futures import ThreadPoolExecutor

import redis

from budget import Budget, OverBudget

LIMIT, HIGHEST, REAL = 100_000, 12_000, 8_000  # micro-dollars


def model_call() -> None:
    time.sleep(0.3)


def check_then_add(client: redis.Redis) -> int:
    """What most people write first."""

    def work(_):
        if int(client.get("naive") or 0) >= LIMIT:
            return
        model_call()
        client.incrby("naive", REAL)

    client.delete("naive")
    run(work)
    return int(client.get("naive"))


def reserve_then_settle(client: redis.Redis) -> int:
    budget = Budget(client, {"all": LIMIT, "chat": LIMIT}, alert=print)

    def work(_):
        try:
            hold = budget.reserve("chat", HIGHEST)
        except OverBudget:
            return
        model_call()
        budget.settle(hold, REAL)

    for key in client.scan_iter("budget:*"):
        client.delete(key)
    run(work)
    return budget.used()


def run(work) -> None:
    with ThreadPoolExecutor(40) as pool:
        list(pool.map(work, range(40)))


if __name__ == "__main__":
    url = os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/15")  # a test database
    client = redis.Redis.from_url(url, decode_responses=True)
    for name, function in (
        ("check, then add", check_then_add),
        ("reserve, then settle", reserve_then_settle),
    ):
        spent = function(client)
        print(f"{name:22}{spent:>9,} of {LIMIT:,}  ({spent / LIMIT:.0%})")
