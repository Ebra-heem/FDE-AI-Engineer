"""Stands between us and the real API and breaks things. python faulty_proxy.py MODE

It listens on port 8091. REAL_API is the address of the real API.
Modes: ok, flaky, down, slow, drip, html, redirect
"""

import os
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REAL = os.environ.get("REAL_API", "http://127.0.0.1:8000")


class Proxy(BaseHTTPRequestHandler):
    mode = "ok"
    seen = 0

    def do_GET(self):
        cls = type(self)
        cls.seen += 1
        if self.mode == "down" or (self.mode == "flaky" and cls.seen % 2):
            return self.reply(503, b"Service Unavailable", "text/plain")
        if self.mode == "slow":
            time.sleep(20)
        if self.mode == "html":
            page = b"<html><h1>We will be back soon</h1></html>"
            return self.reply(200, page, "text/html")
        if self.mode == "redirect":
            self.send_response(302)
            self.send_header("Location", f"http://localhost:8092{self.path}")
            self.send_header("Content-Length", "0")
            return self.end_headers()
        names = ("Authorization", "Accept", "X-Request-Id")
        headers = {n: self.headers[n] for n in names if self.headers[n]}
        try:
            with urllib.request.urlopen(
                urllib.request.Request(REAL + self.path, headers=headers)
            ) as real:
                self.reply(real.status, real.read(), real.headers["Content-Type"])
        except urllib.error.HTTPError as err:
            self.reply(err.code, err.read(), err.headers["Content-Type"])

    def reply(self, status: int, body: bytes, kind: str):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.mode != "drip":
            self.wfile.write(body)
            return
        for byte in body:
            self.wfile.write(bytes([byte]))
            time.sleep(0.2)

    def handle(self):
        try:
            super().handle()
        except ConnectionError:
            pass  # the caller gave up, which is what we wanted to see

    def log_message(self, *args):
        pass


def start(mode: str, port: int = 8091) -> ThreadingHTTPServer:
    handler = type("Handler", (Proxy,), {"mode": mode, "seen": 0})
    return ThreadingHTTPServer(("127.0.0.1", port), handler)


if __name__ == "__main__":
    start(sys.argv[1]).serve_forever()
