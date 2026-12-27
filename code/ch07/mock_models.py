"""Two pretend models for practising the comparison without an API key.

Usage: python mock_models.py [port]
They only match keywords. Their scores say NOTHING about real models.
"""
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SMALL = [
    ("damaged", ["ভাঙা", "crack", "নষ্ট", "noshto"]),
    ("payment", ["টাকা কেটেছে", "taka kete", "refund"]),
    ("wrong_item", ["পাঠিয়েছেন", "but got", "onno karo"]),
    ("delivery", ["পাইনি", "ashe nai", "transit", "parcel"]),
]
LARGE = [
    ("other", ["ঠিকই আছে"]),
    ("damaged", ["ভাঙা", "crack", "noshto", "সেলাই খোলা"]),
    ("payment", ["টাকা", "taka", "refund", "otp"]),
    ("wrong_item", ["পাঠিয়েছেন", "but got", "onno karo"]),
    ("delivery", ["পাইনি", "ashe nai", "transit", "parcel"]),
]
MODELS = {"mock-small": (SMALL, 0.05), "mock-large": (LARGE, 0.20)}


def classify(rules, text):
    text = text.lower()
    for label, keywords in rules:
        if any(keyword in text for keyword in keywords):
            return label
    return "other"


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if body["model"] not in MODELS:
            return self.send(404, {"error": {"message": "unknown model"}})
        rules, delay = MODELS[body["model"]]
        time.sleep(delay)
        texts = [message["content"] for message in body["messages"]]
        used = sum(len(text.split()) for text in texts)
        self.send(200, {
            "id": "mock", "object": "chat.completion", "created": 0,
            "model": body["model"],
            "choices": [{"index": 0, "finish_reason": "stop", "message": {
                "role": "assistant", "content": classify(rules, texts[-1])}}],
            "usage": {"prompt_tokens": used, "completion_tokens": 1,
                      "total_tokens": used + 1},
        })

    def send(self, status, body):
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8090
    print(f"Mock models on http://127.0.0.1:{port}/v1 (Ctrl+C to stop)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
