"""Handle one complaint, with a person who approves, and progress saved in a file.

Usage:
  python desk_cli.py ask C-1 "SD-30101 এখনো আসেনি। আমি টাকা ফেরত চাই।"
  python desk_cli.py waiting
  python desk_cli.py approve <run_id> <your name>
  python desk_cli.py decline <run_id> <your name>
  python desk_cli.py resume <run_id>          (after a crash)
"""
import os
import sys

import openai

from desk import Desk
from investigator import Limits, Runs, advance, decide, message_for, start
from support import Courier, open_shop


def main(argv: list[str]) -> int:
    db = open_shop(os.environ.get("SHOP_DB", "shop.db"))
    runs = Runs(db)
    match argv[1:]:
        case ["ask", customer_id, question]:
            run = start(customer_id, question)
        case ["waiting"]:
            for row in db.execute("SELECT run_id FROM runs WHERE status = 'waiting'"):
                print(row[0], runs.load(row[0]).waiting)
            return 0
        case ["approve" | "decline" as word, run_id, person]:
            run = decide(runs.load(run_id), runs, db, person, word == "approve")
        case ["resume", run_id]:
            run = runs.load(run_id)
        case _:
            print(__doc__, file=sys.stderr)
            return 2
    seconds = float(os.environ.get("MAX_SECONDS", "120"))
    before = len(run.calls)
    advance(openai.OpenAI(timeout=seconds), os.environ["MODEL"], run,
            Desk(db, run.customer_id, Courier()), runs, Limits(seconds=seconds))
    for call in run.calls[before:]:
        print("  tool:", call)
    print(f"run {run.run_id}: {run.status} {run.stopped_by}\n{message_for(run, db)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
