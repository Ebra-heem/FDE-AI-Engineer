"""Monthly cost from measured tokens. Usage: python cost.py results/3-simple.jsonl

The prices in prices.json are fictional. Put in the price sheet of your provider.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
QUESTIONS_A_DAY = {"pilot, 5 agents": 60, "all, 60 agents": 720}
DAYS = 30
RETRY = 1.10  # one question in ten is asked again
FIXED_TAKA = 6_000  # server, database, backup: a guess, ask the operations team


def per_question(rows: list[dict], price: dict) -> float:
    """USD for one average question, without any discount for cached tokens."""
    used = {k: sum(r["tokens"][k] for r in rows) / len(rows) for k in ("in", "out")}
    return (used["in"] * price["input"] + used["out"] * price["output"]) / 1_000_000


def month(usd: float, a_day: int, rate: float) -> float:
    return usd * a_day * DAYS * RETRY * rate


def main(path: str) -> None:
    rows = [json.loads(line) for line in Path(path).read_text("utf-8").splitlines()]
    sheet = json.loads((HERE / "prices.json").read_text("utf-8"))
    rate = sheet["bdt_per_usd"]
    for name, price in sheet["models"].items():
        usd = per_question(rows, price)
        print(f"{name}: {usd * rate:.3f} taka for one question")
        for size, a_day in QUESTIONS_A_DAY.items():
            model = month(usd, a_day, rate)
            print(
                f"  {size:18}{model:>9,.0f} + {FIXED_TAKA:,} = {model + FIXED_TAKA:,.0f}"
            )


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
