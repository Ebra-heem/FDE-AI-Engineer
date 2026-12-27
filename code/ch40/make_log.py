"""Makes review.jsonl and audit.jsonl for practice. SIMULATED: no real pilot is behind it."""

import json
import random

DRAFT = "Use a mobile hotspot and then call the IT desk."
TOPICS = {
    # topic: (share of tickets, chance in week 1, chance in week 6) of a good draft
    "password": (40, 0.62, 0.80),
    "vpn": (25, 0.50, 0.72),
    "printer": (17, 0.35, 0.60),
    "other": (18, 0.08, 0.10),  # no runbook for these
}
PEOPLE = {
    "R1": (6, 40),
    "R2": (8, 45),
    "R3": (1, 3),
}  # seconds before Send; R3 hurries


def one(rng: random.Random, week: int, number: int) -> dict:
    topic = rng.choices(list(TOPICS), [t[0] for t in TOPICS.values()])[0]
    _, first, last = TOPICS[topic]
    good = rng.random() < first + (last - first) * (week - 1) / 5
    who = rng.choice(list(PEOPLE))
    if good or rng.random() < (0.85 if who == "R3" else 0.04):
        action = "sent"
    elif topic == "other":
        action = rng.choice(["passed_on", "passed_on", "thrown_away"])
    else:
        action = rng.choices(["edited", "thrown_away", "passed_on"], [7, 2, 1])[0]
    final = DRAFT if action == "sent" else ""
    if action == "edited":
        final = rng.choice(
            ["Hello, " + DRAFT, DRAFT + " Extension 4410.", "Restart it."]
        )
    return {
        "id": f"w{week}-{number}", "week": week, "topic": topic, "who": who,
        "action": action, "draft": DRAFT, "final": final,
        "seconds": rng.randint(*PEOPLE[who]), "really_right": good,
    }  # fmt: skip


def main() -> None:
    rng = random.Random(40)
    rows = [one(rng, week, n) for week in range(1, 7) for n in range(120)]
    audit = []
    for week in range(1, 7):
        sent = [r for r in rows if r["week"] == week and r["action"] == "sent"]
        audit += [
            {"id": r["id"], "week": week, "right": r["really_right"]}
            for r in rng.sample(sent, min(50, len(sent)))
        ]
    for row in rows:
        del row["really_right"]  # nobody knows this in a real pilot
    for name, lines in (("review", rows), ("audit", audit)):
        with open(f"{name}.jsonl", "w", encoding="utf-8") as file:
            file.writelines(json.dumps(line) + "\n" for line in lines)


if __name__ == "__main__":
    main()
