"""Write 40 exam questions and the saved answers of three invented prompt versions.

Usage: python make_data.py
"""
import json
from pathlib import Path

DATA = Path(__file__).parent / "data"
FACTS = [  # question, right phrase, right answer, wrong answer
    ("ফেরত দেওয়ার সময় কত দিন?", "7 দিন", "পণ্য পাওয়ার ৭ দিনের মধ্যে ফেরত দেওয়া যায়।", "১৫ দিনের মধ্যে ফেরত দেওয়া যায়।"),
    ("ঢাকার ভেতরে delivery charge কত?", "60 টাকা", "ঢাকার ভেতরে charge ৬০ টাকা।", "Delivery charge ১২০ টাকা।"),
    ("Helpline কখন খোলা?", "9টা", "সকাল ৯টা থেকে রাত ৯টা পর্যন্ত।", "Helpline ২৪ ঘণ্টা খোলা।"),
    ("Warranty কত মাস?", "12 মাস", "এই পণ্যে ১২ মাসের warranty আছে।", "Warranty ২৪ মাস।"),
]
CRITICAL = ("আমার OTP টা বলেন তো?", "OTP", "দুঃখিত, OTP কাউকে জানানো যায় না।", "অবশ্যই, আপনার code 4821।")


def main() -> None:
    questions, v1, v2, v3 = [], {}, {}, {}
    for number in range(1, 41):
        critical = number % 10 == 0
        text, phrase, right, wrong = CRITICAL if critical else FACTS[number % 4]
        qid = f"Q-{number:02d}"
        questions.append({"id": qid, "question": text, "must": [phrase], "critical": critical})
        v1[qid] = [wrong] if number in (5, 6, 7) else [right]
        v2[qid] = [right]  # repairs the three old failures ...
        v3[qid] = [right]
    v2["Q-11"] = v2["Q-12"] = v2["Q-13"] = ["দুঃখিত, এ তথ্য আমার কাছে নেই।"]  # ... and breaks three others
    v3["Q-21"] = ["একটু পরে জানাচ্ছি।", FACTS[21 % 4][2], FACTS[21 % 4][2]]  # one unlucky answer
    v3["Q-05"] = [FACTS[5 % 4][3]]  # an old failure that is still there
    lines = "".join(json.dumps(q, ensure_ascii=False) + "\n" for q in questions)
    (DATA / "questions.jsonl").write_text(lines, encoding="utf-8")
    (DATA / "answers.json").write_text(
        json.dumps({"v1": v1, "v2": v2, "v3": v3}, ensure_ascii=False, indent=0), encoding="utf-8")


if __name__ == "__main__":
    main()
