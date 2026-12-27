"""Compare a trusting desk with yours on the same inbox."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import pick  # noqa: E402

work = pick.load(HERE)
from desk import ORDERS, Ledger  # noqa: E402
from model import Script  # noqa: E402


def trusting(row, ask, ledger):
    """Ask until something parses, believe it, and pay with a new key every time."""
    for _ in range(5):
        found = re.search(r"\{.*\}", ask([{"role": "user", "content": row["text"]}]), re.S)
        record = json.loads(found[0]) if found else {}
        if record.get("order_id") in ORDERS:
            ledger.pay(f"key-{ledger.calls}", record["order_id"], ORDERS[record["order_id"]]["amount"])
            return


def main():
    inbox = json.loads((HERE / "data/inbox.json").read_text(encoding="utf-8"))
    print(f"{'':10}{'model calls':>12}{'payments':>10}{'taka paid':>11}")
    for name in ("trusting", "yours"):
        ledger, done, calls = Ledger(), {}, 0
        for row in inbox:
            model = Script(*row["replies"])
            if name == "yours":
                work.handle(row, model, ledger, done)
            else:
                trusting(row, model, ledger)
            calls += model.calls
        print(f"{name:10}{calls:12}{len(ledger.payments):10}{ledger.total:11,}")


if __name__ == "__main__":
    main()
