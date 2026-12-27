"""Scripted replies that show typical extraction failures. Not a real model.

Usage: python mock_server.py [port]
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def record(**changes):
    base = {"order_id": None, "product": None, "quantity": None, "action": None,
            "reason": "other", "delivered_on": None, "quote": ""}
    return json.dumps(base | changes, ensure_ascii=False)


BLENDER = dict(order_id="SD-10233", product="ব্লেন্ডার", reason="damaged", action="refund",
               quote="ভাঙা অবস্থায় পেয়েছি")
SHIRT = dict(order_id="SD-20418", product="shirt", quantity=2, action="exchange",
             reason="wrong_item", quote="wrong color shirt")
COOKER = dict(product="Rice cooker", action="repair", reason="damaged",
              delivered_on="2026-12-20", quote="on hoy na")
SHOES = dict(order_id="SD-31007", product="জুতা", action="exchange",
             reason="not_as_described", quote="ছবির মতো না")
LAMP = dict(product="lamp", action="refund", reason="damaged", quote="arrived cracked")

# word in the message -> reply for the first try, reply for the second try
SCRIPT = {
    "ব্লেন্ডার": [record(**BLENDER)],
    "shirt": ["```json\n" + record(**SHIRT) + "\n```"],
    "cooker": [record(**COOKER | {"action": "fix"}), record(**COOKER)],
    "জুতা": [record(**SHOES)],
    "ফেরত দিতে": [record(reason="changed_mind", quote="ফেরত দিতে চাই")],
    "lamp": [record(**LAMP | {"order_id": "SD-99999"})] * 2,
}


def answer(messages):
    question = messages[1]["content"]
    replies = next((r for word, r in SCRIPT.items() if word in question), ["Sorry?"])
    attempt = sum(message["role"] == "assistant" for message in messages)
    return replies[min(attempt, len(replies) - 1)]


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
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8093
    print(f"Mock model on http://127.0.0.1:{port}/v1 (Ctrl+C to stop)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
