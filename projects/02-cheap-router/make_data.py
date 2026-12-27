"""Write invented customer messages and the saved replies of the two stand-in models.

Usage: python make_data.py
"""
import json
import random
from pathlib import Path

DATA = Path(__file__).parent / "data"
TEMPLATES = {
    "delivery": ["amar order {o} kobe pabo?", "{o} এখনো আসেনি কেন?", "{p} ta kothay ache ekhon?",
                 "Where is my order {o}?", "rider phone dhore na, {o} er jonno", "Order koi?"],
    "refund": ["{p} ভাঙা পেয়েছি, টাকা ফেরত চাই। {o}", "I want my money back for {o}",
               "{o} return korbo, {p} pochondo hoy nai", "refund kobe ashbe {o}?", "Taka ferot den"],
    "payment": ["bKash e taka kete nise but {o} confirm hoy nai", "দুইবার টাকা কেটেছে, {o}",
                "Can I pay for {p} by card?", "{p} কি cash on delivery দেওয়া যাবে?", "bKash number koto?"],
    "product": ["{p} er warranty koto din?", "{p} কি stock-এ আছে?", "Does the {p} come in black?",
                "{p} er dam koto?", "Dam koto?"],
    "other": ["আপনাদের দোকান কোথায়?", "Are you hiring?", "thank you vai", "apnader office kobe khola?",
              "{p} niye ekta video banaite chai"],
}
PRODUCTS = ["ব্লেন্ডার", "headphone", "শাড়ি", "rice cooker", "power bank", "জুতা", "lamp", "keyboard"]


def variant(text: str, rng: random.Random) -> str:
    """The same words, typed a little differently."""
    return rng.choice([text, text.upper(), f"  {text} ", text.replace(" ", "  ")])


def message(rng: random.Random) -> tuple[str, str]:
    label = rng.choices(list(TEMPLATES), weights=[40, 22, 15, 15, 8])[0]
    text = rng.choice(TEMPLATES[label])
    return text.format(o=f"SD-{rng.randint(10000, 99999)}", p=rng.choice(PRODUCTS)), label


def main() -> None:
    rng = random.Random(11)
    replies: dict[str, dict] = {}
    for name, count in [("tune", 300), ("live", 600)]:
        rows = []
        for number in range(1, count + 1):
            text, label = message(rng)
            key = " ".join(text.lower().split())
            wrong = [other for other in TEMPLATES if other != label]
            if key not in replies:
                if rng.random() < 0.78:  # an easy one
                    small = (label if rng.random() < 0.99 else rng.choice(wrong),
                             round(rng.uniform(0.80, 0.99), 2))
                else:
                    small = (label if rng.random() < 0.4 else rng.choice(wrong),
                             round(rng.uniform(0.35, 0.85), 2))
                large = (label if rng.random() < 0.98 else rng.choice(wrong), 0.95)
                replies[key] = {"small": small, "large": large}
            rows.append({"id": f"{name[0].upper()}-{number:03d}", "text": variant(text, rng), "label": label})
        lines = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
        (DATA / f"{name}.jsonl").write_text(lines, encoding="utf-8")
    (DATA / "replies.json").write_text(json.dumps(replies, ensure_ascii=False, indent=0), encoding="utf-8")


if __name__ == "__main__":
    main()
