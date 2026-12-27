"""A keyword matcher that pretends to be a model. Its score proves nothing.

Usage: python mock_server.py [port]
It breaks the layout on purpose the first time it sees "login".
"""
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

RULES = [
    ("payment", ["টাকা", "taka", "otp", "refund"]),
    ("damaged", ["ভাঙা", "crack"]),
    ("wrong_item", ["chaisilam", "wrong"]),
    ("delivery", ["আসেনি", "kobe pabo", "ঠিকানা"]),
]


def answer(messages):
    text = messages[1]["content"]
    lower = text.lower()
    category = next((name for name, words in RULES
                     if any(word in lower for word in words)), "other")
    urgent = "yes" if "otp" in lower or "দুইবার" in lower else "no"
    order = re.search(r"SD-[0-9]{5}", text)
    line = f"category={category}; urgent={urgent}; order_id={order[0] if order else 'none'}"
    first_try = len(messages) == 2
    return f"Sure! Here it is:\n{line}" if first_try and "login" in lower else line


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        data = json.dumps({
            "id": "mock", "object": "chat.completion", "created": 0,
            "model": body["model"],
            "choices": [{"index": 0, "finish_reason": "stop", "message": {
                "role": "assistant", "content": answer(body["messages"])}}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        }).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8091
    print(f"Mock model on http://127.0.0.1:{port}/v1 (Ctrl+C to stop)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
