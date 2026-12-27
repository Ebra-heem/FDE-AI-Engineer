"""Makes tickets.csv, a made-up export with the usual dirt in it. Not real data."""

import csv
import random
from datetime import datetime, timedelta

KINDS = [
    ("password", 34, "Cannot log in, password expired", "Reset in AD, runbook 3.1"),
    ("vpn", 21, "VPN does not connect from home", "New certificate, runbook 5.2"),
    ("printer", 14, "Printer shows offline", "Restarted the queue, runbook 7.4"),
    ("email", 9, "Outlook asks for the password again", "Cleared the profile"),
    ("", 12, "pls help urgent", "done"),
    ("other", 10, "Core banking screen is slow", "Sent to the vendor"),
]


def main() -> None:
    rng = random.Random(37)
    start = datetime(2026, 11, 1, 9)
    rows = []
    for number in range(1, 1201):
        kind, _, question, solution = rng.choices(KINDS, [k[1] for k in KINDS])[0]
        opened = start + timedelta(minutes=rng.randrange(38 * 24 * 60))
        closed = opened + timedelta(minutes=round(rng.lognormvariate(5.2, 0.9)))
        if rng.random() < 0.02:
            closed = opened - timedelta(hours=6)  # two servers, two time zones
        if rng.random() < 0.35:
            solution = rng.choice(["done", "ok", "Solved", "-"])
        ended = "" if rng.random() < 0.05 else closed.isoformat()
        rows.append(
            [f"IT-{number}", opened.isoformat(), ended, kind, question, solution]
        )
    rows += rng.sample(rows, 30)
    with open("tickets.csv", "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            ["id", "opened", "closed", "category", "question", "solution"]
        )
        writer.writerows(rows)


if __name__ == "__main__":
    main()
