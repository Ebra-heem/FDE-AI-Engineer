"""Orders, courier and refund rules of an online shop. All data is made up.

Money moves only in pay_refund, and only once for each order.
"""

import json
import sqlite3
from datetime import date

TODAY = date(2026, 12, 26)
DELIVERY_FEE = 120
POLICY = {
    "late_or_lost": (
        "Full refund if the courier lost the parcel, or if it is still not delivered"
        " more than 7 days after the promised date. Before that, ask the customer to"
        " wait."
    ),
    "damaged": (
        "Full refund if the customer reports damage within 3 days of delivery."
    ),
    "changed_mind": (
        f"Refund of the price minus {DELIVERY_FEE} taka if asked within 7 days of"
        " delivery. Not for electronics."
    ),
}
SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (order_id TEXT PRIMARY KEY, customer_id TEXT, item TEXT,
    category TEXT, price INTEGER, promised_on TEXT, tracking_id TEXT);
CREATE TABLE IF NOT EXISTS refunds (order_id TEXT PRIMARY KEY, amount INTEGER, reason TEXT,
    approved_by TEXT);"""
ORDERS = [
    ("SD-30101", "C-1", "school bag", "bags", 1450, "2026-12-12", "TR-501"),
    ("SD-30102", "C-1", "bedsheet", "home", 980, "2026-12-24", "TR-502"),
    ("SD-30103", "C-1", "wall clock", "home", 760, "2026-12-20", "TR-503"),
    ("SD-30104", "C-1", "tea set", "home", 2100, "2026-12-24", "TR-504"),
    ("SD-30105", "C-1", "glass jar", "home", 540, "2026-12-15", "TR-505"),
    ("SD-30106", "C-1", "shirt", "clothing", 1250, "2026-12-22", "TR-506"),
    ("SD-30107", "C-1", "headphone", "electronics", 1890, "2026-12-23", "TR-507"),
    ("SD-40001", "C-2", "saree", "clothing", 5200, "2026-12-10", "TR-601"),
]
PARCELS = {
    "TR-501": {
        "status": "in_transit",
        "last_seen": "Cumilla hub",
        "last_update": "2026-12-10",
    },
    "TR-502": {
        "status": "in_transit",
        "last_seen": "Dhaka hub",
        "last_update": "2026-12-25",
    },
    "TR-503": {
        "status": "lost",
        "last_seen": "Bogura hub",
        "last_update": "2026-12-19",
    },
    "TR-504": {"status": "delivered", "delivered_on": "2026-12-24"},
    "TR-505": {"status": "delivered", "delivered_on": "2026-12-15"},
    "TR-506": {"status": "delivered", "delivered_on": "2026-12-22"},
    "TR-507": {"status": "delivered", "delivered_on": "2026-12-23"},
    "TR-601": {
        "status": "in_transit",
        "last_seen": "Sylhet hub",
        "last_update": "2026-12-09",
    },
}


class CourierDown(Exception):
    """The courier's API did not answer."""


class Courier:
    """Stands in for the API of another company.

    fail_first=n: the first n requests fail. busy=True: it answers, but never with a result.
    """

    def __init__(self, fail_first: int = 0, busy: bool = False):
        self.fail_first, self.busy, self.requests = fail_first, busy, 0

    def track(self, tracking_id: str) -> dict | None:
        self.requests += 1
        if self.requests <= self.fail_first:
            raise CourierDown("connection timed out after 5 s")
        if self.busy:
            return {
                "status": "processing",
                "message": "result not ready yet, ask again",
            }
        return PARCELS.get(tracking_id)


def open_shop(path: str = ":memory:") -> sqlite3.Connection:
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    with db:
        db.executemany(
            "INSERT OR IGNORE INTO orders VALUES (?, ?, ?, ?, ?, ?, ?)", ORDERS
        )
    return db


def get_order(db, customer_id: str, order_id: str) -> dict | None:
    row = db.execute(
        "SELECT * FROM orders WHERE order_id = ? AND customer_id = ?",
        (order_id, customer_id),
    ).fetchone()
    return dict(row) if row else None


def refund_amount(order: dict, parcel: dict, reason: str) -> int:
    """Apply the policy to the facts. Raises ValueError with the rule that was not met."""
    if parcel["status"] not in ("in_transit", "delivered", "lost"):
        raise ValueError("the courier has not said where the parcel is")
    delivered = parcel["status"] == "delivered"
    if reason == "lost" and parcel["status"] != "lost":
        raise ValueError(f"the courier does not say lost, it says {parcel['status']}")
    if reason == "late":
        days = (TODAY - date.fromisoformat(order["promised_on"])).days
        if delivered or days <= 7:
            raise ValueError(
                "already delivered"
                if delivered
                else (
                    f"only {days} days after the promised date, the rule is more"
                    " than 7"
                )
            )
    if reason in ("damaged", "changed_mind"):
        limit = 3 if reason == "damaged" else 7
        if not delivered:
            raise ValueError("the parcel is not delivered yet")
        days = (TODAY - date.fromisoformat(parcel["delivered_on"])).days
        if days > limit:
            raise ValueError(f"delivered {days} days ago, the limit is {limit}")
        if reason == "changed_mind" and order["category"] == "electronics":
            raise ValueError("electronics cannot be returned for a change of mind")
    return order["price"] - (DELIVERY_FEE if reason == "changed_mind" else 0)


def pay_refund(db, order_id: str, amount: int, reason: str, approved_by: str) -> dict:
    """Safe to call twice: the primary key allows one refund per order."""
    with db:
        done = db.execute(
            "INSERT OR IGNORE INTO refunds VALUES (?, ?, ?, ?)",
            (order_id, amount, reason, approved_by),
        ).rowcount
    return {
        "status": "refunded" if done else "already refunded",
        "order_id": order_id,
        "amount": amount,
    }


def as_text(result: dict) -> str:
    return json.dumps(result, ensure_ascii=False)
