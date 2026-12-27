"""Print invented university notices as JSON lines. Same seed, same notices.

Usage: python make_notices.py 20000 > notices.jsonl
"""
import json
import random
import sys

# share of all notices, in percent; STA is deliberately tiny
DEPARTMENTS = {"CSE": 30, "BBA": 25, "EEE": 15, "ENG": 11, "LAW": 8, "CIV": 5,
               "TEX": 3, "PHA": 2, "STA": 1}
COURSES = ["Data Structures", "Business Communication", "Circuit Analysis", "Phonetics",
           "Constitutional Law", "Structural Design", "Yarn Technology", "Pharmacology",
           "Probability", "Microeconomics", "Operating Systems", "Accounting", "Calculus",
           "Technical Writing", "Machine Learning", "Marketing", "Physics", "Research Methods"]
TEMPLATES = [
    "{course} কোর্সের ক্লাস {day} {month} {time}-এ {room} নম্বর কক্ষে হবে।",
    "{course} কোর্সের মিডটার্ম পরীক্ষা পিছিয়ে {day} {month} করা হয়েছে। কক্ষ {room}।",
    "{course} assignment জমা দেওয়ার শেষ তারিখ {day} {month}, {time}।",
    "The {course} class test is on {day} {month} at {time} in room {room}.",
    "The {course} lab in room {room} is closed on {day} {month} for maintenance.",
    "Results for {course} will be published on {day} {month}. Collect scripts from room {room}.",
    "{day} {month} {course} বিষয়ে seminar, কক্ষ {room}, সময় {time}। Registration করতে হবে।",
    "Students who missed the {course} quiz may sit for a make-up on {day} {month}, room {room}.",
    "{course} শিক্ষকের office hour এখন থেকে {time}, কক্ষ {room}। কার্যকর {day} {month}।",
    "{course} project-এর দলের তালিকা {day} {month}-এর মধ্যে {room} নম্বর কক্ষে জমা দিন।",
]
MONTHS = ["January", "February", "March", "April", "May", "June",
          "July", "August", "September", "October", "November", "December"]


def notices(count: int, seed: int = 14):
    rng, seen = random.Random(seed), set()
    while len(seen) < count:
        text = rng.choice(TEMPLATES).format(
            course=rng.choice(COURSES), day=rng.randint(1, 28), month=rng.choice(MONTHS),
            time=f"{rng.randint(8, 17)}:{rng.choice(['00', '30'])}", room=rng.randint(101, 940))
        if text in seen:
            continue
        seen.add(text)
        department = rng.choices(list(DEPARTMENTS), list(DEPARTMENTS.values()))[0]
        yield {"id": f"N-{len(seen):05d}", "department": department, "text": text}


if __name__ == "__main__":
    for notice in notices(int(sys.argv[1])):
        print(json.dumps(notice, ensure_ascii=False))
