"""Leave records of a fictional university. No MCP here, only ordinary Python."""

import sqlite3
from datetime import date, timedelta

YEARLY = {"casual": 10, "sick": 14, "earned": 20}
HOLIDAYS = {
    date(2026, 12, 16): "Victory Day",
    date(2027, 2, 21): "Language Martyrs' Day",
}
WEEKEND = (4, 5)  # Friday and Saturday

SCHEMA = """
CREATE TABLE IF NOT EXISTS employees (
    id TEXT PRIMARY KEY, name TEXT, manager_id TEXT);
CREATE TABLE IF NOT EXISTS leave_taken (
    employee_id TEXT, kind TEXT, days INTEGER, reason TEXT);
"""
EMPLOYEES = [
    ("2201", "Farhana", None),
    ("2207", "Tanvir", "2201"),
    ("2208", "Nasrin", "2201"),
    ("2310", "Imran", None),
]
TAKEN = [
    ("2207", "casual", 7, "family event"),
    ("2207", "sick", 2, "fever"),
    ("2208", "sick", 9, "surgery"),
    ("2310", "earned", 5, "travel"),
]


def open_db(path: str = ":memory:") -> sqlite3.Connection:
    db = sqlite3.connect(path, check_same_thread=False)
    db.executescript(SCHEMA)
    if not db.execute("SELECT 1 FROM employees").fetchone():
        db.executemany("INSERT INTO employees VALUES (?, ?, ?)", EMPLOYEES)
        db.executemany("INSERT INTO leave_taken VALUES (?, ?, ?, ?)", TAKEN)
        db.commit()
    return db


def may_see(db: sqlite3.Connection, caller: str, employee_id: str) -> bool:
    """People see their own record, and managers see the people who report to them."""
    if caller == employee_id:
        found = db.execute("SELECT 1 FROM employees WHERE id = ?", (caller,))
    else:
        found = db.execute(
            "SELECT 1 FROM employees WHERE id = ? AND manager_id = ?",
            (employee_id, caller),
        )
    return found.fetchone() is not None


def balance(db: sqlite3.Connection, employee_id: str) -> dict[str, int]:
    """Days left for each kind of leave. Reasons never leave this file."""
    rows = db.execute(
        "SELECT kind, SUM(days) FROM leave_taken WHERE employee_id = ? GROUP BY kind",
        (employee_id,),
    )
    taken = dict(rows.fetchall())
    return {kind: days - taken.get(kind, 0) for kind, days in YEARLY.items()}


def leave_days(start: date, end: date) -> int:
    """Working days from start to end, both included."""
    if end < start:
        raise ValueError("end is before start")
    if (end - start).days > 366:
        raise ValueError("the period is longer than one year")
    days = (start + timedelta(n) for n in range((end - start).days + 1))
    return sum(d.weekday() not in WEEKEND and d not in HOLIDAYS for d in days)
