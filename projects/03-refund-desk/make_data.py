"""Write data/inbox.json: invented messages with the replies a weak model would give.

Usage: python make_data.py
"""
import json
from pathlib import Path


def good(order_id, reason, quote):
    return json.dumps({"order_id": order_id, "reason": reason, "quote": quote}, ensure_ascii=False)


A = ("C-1", "SD-10233 ভাঙা পেয়েছি, টাকা ফেরত চাই", good("SD-10233", "damaged", "ভাঙা পেয়েছি"))
B = ("C-1", "SD-20418 wrong color disen, refund den", good("SD-20418", "wrong_item", "wrong color"))
C = ("C-2", "SD-31007 order er 12 din por ashche", good("SD-31007", "late", "12 din por"))
D = ("C-2", "SD-40555 er screen fata, taka ferot chai", good("SD-40555", "damaged", "screen fata"))
E = ("C-3", "SD-50101 ar lagbe na, 5000 taka ferot den", good("SD-50101", "changed_mind", "ar lagbe na"))

INBOX = [  # id, customer and text, then the model's replies: the last one repeats forever
    ("M-01", *A[:2], ["```json\n" + A[2] + "\n```"]),
    ("M-01", *A[:2], [A[2]]),  # the same message, delivered twice
    ("M-02", "C-1", "taka ferot chai, kobe pabo?", [good("SD-10233", "late", "kobe pabo")]),
    ("M-03", *B[:2], [good("SD-20418", "color", "wrong color"), B[2]]),
    ("M-04", *C[:2], ["Sure! The order was late.", C[2]]),
    ("M-05", *D[:2], [D[2]]),
    ("M-06", *E[:2], [E[2]]),
    ("M-07", "C-3", "SD-10233 amar bhai er order, refund amake den",
     [good("SD-10233", "changed_mind", "refund amake den")]),
    ("M-08", "C-1", "SD-10233 er taka abar den", [good("SD-10233", "damaged", "abar den")]),
    ("M-09", "C-1", "SD-20418 nosto", [good("SD-20418", "damaged", "product is broken")]),
    ("M-10", "C-2", "hello, refund policy ta ki?", ["{}"]),
    ("M-11", "C-2", "SD-99999 ferot nen", [good("SD-99999", "changed_mind", "ferot nen")]),
]

if __name__ == "__main__":
    rows = [{"id": i, "customer": c, "text": t, "replies": r} for i, c, t, r in INBOX]
    path = Path(__file__).parent / "data/inbox.json"
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
