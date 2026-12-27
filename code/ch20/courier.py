"""A small made-up courier database: 8 days, 4 hubs, 240 parcels."""
import random
import sqlite3
from datetime import date, timedelta

HUBS = {"Dhaka": "R-1", "Chattogram": "R-2", "Sylhet": "R-3", "Khulna": "R-4"}
RIDERS = [("R-1", "Kamrul", "01700-000001"), ("R-2", "Shapla", "01700-000002"),
          ("R-3", "Bijoy", "01700-000003"), ("R-4", "Nasrin", "01700-000004")]
REASONS = ("customer_unreachable", "wrong_address", "refused", "vehicle_problem")
NOTES = {  # what riders really type: short, mixed languages, several ways to say one thing
    "customer_unreachable": ["phone off", "৩ বার কল দিয়েছি, ধরেনি", "customer phone dhore na",
                             "No answer at the door or on the phone"],
    "wrong_address": ["বাসা নম্বর ভুল", "address e keu nai, onno barir thikana",
                      "House number does not exist", "রাস্তার নাম মেলে না"],
    "refused": ["নিতে চায় না", "customer said he did not order this", "taka nai bole nilo na",
                "Refused, wants a different colour"],
    "vehicle_problem": ["bike noshto", "চাকা পাংচার, আজ যেতে পারিনি", "Van broke down on the way"]}
FIRST_DAY = date(2026, 12, 14)
DAYS = [(FIRST_DAY + timedelta(days=n)).isoformat() for n in range(8)]


def open_courier() -> tuple[sqlite3.Connection, dict[str, str]]:
    """Return the database and, only for grading, the true reason of each failure."""
    db, pick, truth = sqlite3.connect(":memory:"), random.Random(20), {}
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE riders (rider_id TEXT PRIMARY KEY, name TEXT, phone TEXT);
        CREATE TABLE parcels (parcel_id TEXT PRIMARY KEY, day TEXT, hub TEXT, rider_id TEXT,
                              status TEXT, cash_due INTEGER, note TEXT);""")
    db.executemany("INSERT INTO riders VALUES (?, ?, ?)", RIDERS)
    for number in range(240):
        parcel, day = f"DJ-{1000 + number}", DAYS[number // 30]
        hub = pick.choice(list(HUBS))
        note, failed = None, pick.random() < 0.3
        if failed:
            truth[parcel] = pick.choices(REASONS, weights=(4, 3, 2, 1))[0]
            note = pick.choice(NOTES[truth[parcel]])
        db.execute("INSERT INTO parcels VALUES (?, ?, ?, ?, ?, ?, ?)",
                   (parcel, day, hub, HUBS[hub], "failed" if failed else "delivered",
                    pick.randrange(300, 4000, 50), note))
    return db, truth


def day_counts(db, day: str) -> dict:
    rows = db.execute("SELECT hub, status, count(*) AS n FROM parcels WHERE day = ?"
                      " GROUP BY hub, status", (day,)).fetchall()
    counts = {hub: {"delivered": 0, "failed": 0} for hub in HUBS}
    for row in rows:
        counts[row["hub"]][row["status"]] = row["n"]
    return counts


def failures(db, day: str, hub: str | None = None) -> list[dict]:
    rows = db.execute("SELECT parcel_id, hub, note FROM parcels WHERE day = ? AND status = 'failed'"
                      " AND (? IS NULL OR hub = ?) ORDER BY parcel_id", (day, hub, hub))
    return [dict(row) for row in rows]


def parcel(db, parcel_id: str) -> dict | None:
    row = db.execute("SELECT * FROM parcels WHERE parcel_id = ?", (parcel_id,)).fetchone()
    return dict(row) if row else None


def rider(db, rider_id: str) -> dict | None:
    row = db.execute("SELECT * FROM riders WHERE rider_id = ?", (rider_id,)).fetchone()
    return dict(row) if row else None
