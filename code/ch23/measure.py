"""python measure.py: the same questions with both wrappers, API healthy and down."""

import json
import os
import threading
from pathlib import Path

import openai

import faulty_proxy
import naive
from orders_api import OrdersApi
from support_agent import answer, get_order

CUSTOMER = "C-1001"
os.environ["ORDERS_API_URL"] = "http://127.0.0.1:8091/api"
cases = [json.loads(line) for line in Path("questions.jsonl").open(encoding="utf-8")]


def raw(arguments: str) -> str:
    return naive.order(CUSTOMER, json.loads(arguments)["number"])


for mode in ("ok", "down", "flaky"):
    for name in ("naive", "ours"):
        proxy = faulty_proxy.start(mode)
        threading.Thread(target=proxy.serve_forever, daemon=True).start()
        api = OrdersApi.from_env()
        lookup = raw if name == "naive" else lambda a: get_order(api, CUSTOMER, a)
        client, model = openai.OpenAI(), os.environ["MODEL"]
        rows = [{**c, **answer(client, model, lookup, c["question"])} for c in cases]
        proxy.shutdown()
        proxy.server_close()
        Path("runs").mkdir(exist_ok=True)
        lines = [json.dumps(row, ensure_ascii=False) + "\n" for row in rows]
        Path(f"runs/{mode}-{name}.jsonl").write_text("".join(lines), encoding="utf-8")
        average = sum(row["tokens"] for row in rows) / len(rows)
        print(f"{mode:<6} {name:<6} average tokens {average:.0f}")
