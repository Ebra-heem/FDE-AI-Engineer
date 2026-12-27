"""A tiny order database. Every query carries the customer id."""
import sqlite3

SEED = """
CREATE TABLE orders (
    order_id    TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    item        TEXT NOT NULL,
    status      TEXT NOT NULL CHECK (status IN ('packing', 'on_the_way', 'delivered', 'cancelled')),
    expected_on TEXT
);
INSERT INTO orders VALUES
    ('SD-10233', 'C-1', 'blender',     'on_the_way', '2026-12-28'),
    ('SD-10290', 'C-1', 'rice cooker', 'packing',    '2026-12-30'),
    ('SD-20418', 'C-2', 'shirt',       'delivered',  NULL);
"""


def open_shop() -> sqlite3.Connection:
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript(SEED)
    return db


def list_orders(db, customer_id: str) -> list[dict]:
    rows = db.execute(
        "SELECT order_id, item, status FROM orders WHERE customer_id = ?"
        " ORDER BY order_id DESC LIMIT 10", (customer_id,))
    return [dict(row) for row in rows]


def get_order(db, customer_id: str, order_id: str) -> dict | None:
    row = db.execute(
        "SELECT order_id, item, status, expected_on FROM orders"
        " WHERE order_id = ? AND customer_id = ?", (order_id, customer_id)).fetchone()
    return dict(row) if row else None


def cancel_order(db, customer_id: str, order_id: str) -> dict:
    """Cancel only while packing. Safe to call twice."""
    with db:
        db.execute(
            "UPDATE orders SET status = 'cancelled'"
            " WHERE order_id = ? AND customer_id = ? AND status = 'packing'",
            (order_id, customer_id))
    order = get_order(db, customer_id, order_id)
    if order is None:
        return {"error": "order not found"}
    if order["status"] != "cancelled":
        return {"error": f"cannot cancel, status is {order['status']}"}
    return {"order_id": order_id, "status": "cancelled"}
