"""A stand-in for the tracking API of Drutojan. Usage: python tracking.py [port]"""

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# number: status, place, promised day, hours since the last scan. All invented
PARCELS = {
    "DJ-400101": ("in transit", "Cumilla hub", "2026-12-29", 5),
    "DJ-400102": ("delivered", "Mirpur, Dhaka", "2026-12-26", 20),
    "DJ-400103": ("returning to merchant", "Khulna hub", "2026-12-24", 9),
    "DJ-400104": ("out for delivery", "Sylhet hub", "2026-12-27", 1),
    "DJ-400105": ("in transit", "Bogura hub", "2026-12-20", 190),  # no scan for days
    "DJ-400106": ("waiting for the receiver", "Uttara hub", "2026-12-27", 3),
}
DOWN = "DJ-499999"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        number = self.path.rpartition("/")[2]
        if self.headers.get("Authorization") != "Bearer dev-token":
            return self.reply(401, {})
        if number == DOWN:
            return self.reply(503, {})
        if not re.fullmatch(r"DJ-\d{6}", number) or number not in PARCELS:
            return self.reply(404, {})
        status, place, promised, hours = PARCELS[number]
        scan = datetime.now(timezone.utc) - timedelta(hours=hours)
        self.reply(
            200,
            {
                "number": number, "status": status, "place": place,
                "promised_on": promised, "last_scan": scan.isoformat(timespec="minutes"),
                "receiver_phone": "01700-000000",  # must never reach the model
            },
        )  # fmt: skip

    def reply(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8044
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
