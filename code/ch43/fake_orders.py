"""A stand-in for the shop's order API, with the same contract as Laravel in chapter 23.

Usage: python fake_orders.py [port]     default 8043, token: dev-token
"""

import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SHIRT = {"item": "panjabi", "total": 1850}
ORDERS = {  # invented customers and orders
    "C-1001": {
        "SD-50101": {"item": "school bag", "total": 1450, "status": "shipped",
                     "promised_on": "2026-12-30"},
        "SD-50102": {"item": "pressure cooker", "total": 2300, "status": "on_hold",
                     "promised_on": None, "internal_note": "Fraud check: 3 refund claims"},
        "SD-50103": {"item": "desk lamp", "total": 990, "status": "delivered",
                     "promised_on": "2026-12-22"},
    },
    "C-1002": {
        "SD-50201": SHIRT | {"status": "packed", "promised_on": "2026-12-29"},
        "SD-50202": {"item": "wall clock", "total": 760, "status": "cancelled",
                     "promised_on": None},
    },
}  # fmt: skip
BROKEN = "SD-59999"  # the service answers 503 for this number
PATH = re.compile(r"/v1/customers/([\w-]+)/orders/(SD-\d{5})")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Authorization") != "Bearer dev-token":
            return self.reply(401, {"message": "Unauthenticated."})
        found = PATH.fullmatch(self.path)
        if not found:
            return self.reply(404, {"message": "Not found."})
        customer, number = found.groups()
        if number == BROKEN:
            return self.reply(503, {"message": "Try later."})
        order = ORDERS.get(customer, {}).get(number)
        # Somebody else's order and no order look the same from outside
        if order is None:
            return self.reply(404, {"message": "Not found."})
        self.reply(200, {"data": {"number": number} | order})

    def reply(self, code: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8043
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
