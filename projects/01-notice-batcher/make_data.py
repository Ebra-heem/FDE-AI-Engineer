"""Write data/notices.json: 240 invented notices, some of them posted twice.

Usage: python make_data.py
"""
import json
import random
from pathlib import Path

SENTENCES = [
    "আগামী {d} তারিখে {p}-এ ক্লাস বন্ধ থাকবে।",
    "{p}-এর শিক্ষার্থীদের {d} তারিখের মধ্যে ফি জমা দিতে হবে।",
    "নির্ধারিত সময়ের পরে কোনো আবেদন গ্রহণ করা হবে না।",
    "বিস্তারিত জানতে {p} অফিসে যোগাযোগ করুন।",
    "পরিচয়পত্র ছাড়া পরীক্ষার হলে প্রবেশ করা যাবে না।",
    "The {p} office will stay open until 4 pm on day {d}.",
    "ফলাফল {d} তারিখ বিকেলে website-এ প্রকাশ করা হবে।",
]
PLACES = ["CSE বিভাগ", "EEE বিভাগ", "BBA বিভাগ", "গ্রন্থাগার", "পরীক্ষা নিয়ন্ত্রক", "ছাত্রী হল"]


def make(count: int, seed: int = 7) -> list[dict]:
    rng = random.Random(seed)
    notices = []
    for number in range(1, count + 1):
        if notices and rng.random() < 0.15:  # the same notice, posted again with extra spaces
            body = "  " + rng.choice(notices)["body"].replace(" ", "  ", 2) + "\n"
        else:
            size = rng.choice([1, 2, 3, 4, 6, 9, 14])
            body = " ".join(rng.choice(SENTENCES).format(d=rng.randint(1, 30), p=rng.choice(PLACES))
                            for _ in range(size))
        notices.append({"id": f"N-{number:05d}", "body": body})
    return notices


if __name__ == "__main__":
    notices = make(240)
    notices[100]["body"] = " ".join([notices[2]["body"]] * 60)  # one attached rule book
    path = Path(__file__).parent / "data/notices.json"
    path.write_text(json.dumps(notices, ensure_ascii=False, indent=1), encoding="utf-8")
