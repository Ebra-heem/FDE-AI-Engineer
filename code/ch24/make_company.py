"""Write the systems of a fictional university into a folder. All data is invented."""

import csv
import json
import sqlite3
import sys
from pathlib import Path

POLICIES = {
    "late-fee.md": (
        "সেমিস্টার ফি-র জরিমানা",
        "নির্ধারিত তারিখের পরে ফি দিলে ৫০০ টাকা জরিমানা দিতে হয়।\n\n"
        "১৫ দিনের বেশি দেরি হলে registration স্থগিত থাকে।",
        ["everyone"],
    ),
    "library.md": (
        "Library ব্যবহারের নিয়ম",
        "একজন ছাত্র একসঙ্গে ৪টি বই ১৪ দিনের জন্য নিতে পারেন।\n\n"
        "হারানো বইয়ের জন্য বর্তমান দাম দিতে হয়।",
        ["everyone"],
    ),
    "hostel.md": (
        "Hostel-এ আসন",
        "আসনের আবেদন প্রতি বছর জানুয়ারিতে নেওয়া হয়। দূরের জেলার ছাত্ররা অগ্রাধিকার পান।",
        ["everyone"],
    ),
    "exam-rules.md": (
        "পরীক্ষার হলে মোবাইল",
        "পরীক্ষার হলে মোবাইল phone নেওয়া নিষেধ। পাওয়া গেলে পরীক্ষা বাতিল হতে পারে।",
        ["everyone"],
    ),
    "staff/leave.md": (
        "কর্মীদের ছুটি",
        "কর্মীরা বছরে ১০ দিন casual leave পান।\n\nছুটির আবেদন তিন দিন আগে দিতে হয়।",
        ["staff"],
    ),
    "staff/salary-review.md": (
        "বেতন পর্যালোচনা",
        "প্রতি জুলাই মাসে বেতন পর্যালোচনা হয়। প্রস্তাবিত গড় বৃদ্ধি ৭ শতাংশ।",
        ["staff"],
    ),
    "scholarship.md": (
        "মেধাবৃত্তি",
        "CGPA ৩.৮০ বা বেশি হলে পরের semester-এর tuition fee-র ২৫ শতাংশ মাফ।",
        ["everyone"],
    ),
    "transport.md": (
        "Bus service",
        "বিশ্ববিদ্যালয়ের bus সকাল ৭টায় ছাড়ে। বন্ধের দিনে bus চলে না।",
        ["everyone"],
    ),
}
FEES = [
    ("F-01", "Tuition fee", 42000, "2027-01-15"),
    ("F-02", "Lab fee", 3500, "2027-01-15"),
    ("F-03", "Library card", 300, "2027-01-31"),
    ("F-04", "Transcript", 500, "any time"),
    ("F-05", "Hostel seat", 9000, "2027-01-20"),
    ("F-06", "Convocation", 4000, "2027-02-10"),
]
TOPICS = ["Class test", "Seminar", "Sports day", "Blood donation", "Club meeting"]


def write_policy(
    root: Path, name: str, title: str, body: str, acl: list[str]
) -> None:
    path = root / "policies" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# {title}\n{body}\n", encoding="utf-8")
    set_access(root, name, acl)


def set_access(root: Path, name: str, acl: list[str]) -> None:
    file = root / "policies" / "_access.json"
    access = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    file.write_text(json.dumps({**access, name: acl}, indent=2), encoding="utf-8")


def write_fees(
    root: Path, rows=FEES, header=("code", "name", "amount", "due")
) -> None:
    with (root / "fees.csv").open("w", encoding="utf-8", newline="") as file:
        csv.writer(file).writerows([header, *rows])


def make(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    for name, (title, body, acl) in POLICIES.items():
        write_policy(root, name, title, body, acl)
    write_fees(root)
    with sqlite3.connect(root / "notices.db") as db:
        db.execute(
            "CREATE TABLE notices (id INTEGER PRIMARY KEY, title TEXT, body TEXT,"
            " audience TEXT, published INTEGER)"
        )
        rows = [
            (
                n,
                f"{TOPICS[n % 5]} notice {n}",
                f"{TOPICS[n % 5]} will be held in room {100 + n} on day {n} of the term.",
                "staff" if n % 10 == 0 else "everyone",
                1,
            )
            for n in range(1, 31)
        ]
        db.executemany("INSERT INTO notices VALUES (?, ?, ?, ?, ?)", rows)


if __name__ == "__main__":
    make(Path(sys.argv[1]))
