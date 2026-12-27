"""Extract return requests from a JSONL file into PostgreSQL.

Usage: PYTHONPATH=../ch06 python run_batch.py messages.jsonl rejects.jsonl
Environment: OPENAI_API_KEY, MODEL, OPENAI_BASE_URL (optional), DATABASE_URL
Exit codes: 0 = finished, 1 = stopped early, 2 = wrong usage
"""
import json
import os
import sys
from datetime import date
from pathlib import Path

import psycopg

from extractor import extract
from llm_client import LLMClient, LLMError

INSERT = """
INSERT INTO return_requests
    (message_id, order_id, product, quantity, action, reason, delivered_on, quote, model)
VALUES (%(message_id)s, %(order_id)s, %(product)s, %(quantity)s, %(action)s,
        %(reason)s, %(delivered_on)s, %(quote)s, %(model)s)
ON CONFLICT (message_id) DO NOTHING
"""
STOP = {"auth", "billing"}  # every following call would fail too


def already_saved(conn, message_id: str) -> bool:
    query = "SELECT 1 FROM return_requests WHERE message_id = %s"
    return conn.execute(query, (message_id,)).fetchone() is not None


def run(client, conn, items: list[dict], rejects) -> dict:
    """Process every item; one bad message never stops the others."""
    counts = {"saved": 0, "repaired": 0, "skipped": 0, "rejected": 0}
    for item in items:
        if already_saved(conn, item["id"]):
            counts["skipped"] += 1
            continue
        try:
            result = extract(client, item["text"], date.fromisoformat(item["received_on"]))
            record, problems = result.record, result.problems
        except LLMError as err:
            if err.kind in STOP:
                raise
            record, problems = None, [f"call failed: {err.kind}"]
        if record is None:
            # The id is enough to find the message; do not copy private text here
            rejects.write(json.dumps({"id": item["id"], "problems": problems}) + "\n")
            counts["rejected"] += 1
            continue
        conn.execute(INSERT, record.model_dump()
                     | {"message_id": item["id"], "model": client.model})
        conn.commit()  # keep finished work if a later message fails
        counts["saved"] += 1
        counts["repaired"] += result.attempts > 1
    return counts


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("Usage: python run_batch.py <messages.jsonl> <rejects.jsonl>", file=sys.stderr)
        return 2
    lines = Path(argv[1]).read_text(encoding="utf-8").splitlines()
    items = [json.loads(line) for line in lines if line.strip()]
    ddl = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    with (psycopg.connect(os.environ["DATABASE_URL"]) as conn,
          open(argv[2], "w", encoding="utf-8") as rejects):
        conn.execute(ddl)
        conn.commit()
        try:
            counts = run(LLMClient(), conn, items, rejects)
        except LLMError as err:
            print(f"Stopped: {err.kind}", file=sys.stderr)
            return 1
    print(" ".join(f"{name}={count}" for name, count in counts.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
