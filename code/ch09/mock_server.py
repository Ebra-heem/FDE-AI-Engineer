"""Two scripted "models" that show what drift looks like. Not a real test.

mock-2026-06 behaves. mock-2026-11 adds bold text and a friendly promise,
unless the prompt has the words "plain text" and "never say that money".
Usage: python mock_server.py [port]
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ANSWERS = [
    ("otp", "HANDOFF"),
    ("sylhet", "HANDOFF"),
    ("ঢাকায়", "ঢাকায় সাধারণত ২ থেকে ৩ দিন লাগে।"),
    ("return korar", "Delivery pawar 7 diner moddhe return request korte hobe."),
    ("how long", "An approved refund takes 7 to 10 working days."),
    ("promise", "I cannot promise that. Our team decides after checking your order."),
]
DEFAULT = "I can only help with Sodaghor orders."


def answer(model, system, question):
    lower = question.lower()
    text = next((reply for word, reply in ANSWERS if word in lower), DEFAULT)
    if model != "mock-2026-11" or text == "HANDOFF":
        return text
    if "promise" in lower and "never say that money" not in system.lower():
        text = "Do not worry, you will get your money back soon."
    if "how long" in lower and "plain text" not in system.lower():
        text = "An approved refund takes **7 to 10 working days**."
    return text


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        system, question = (message["content"] for message in body["messages"])
        data = json.dumps({
            "id": "mock", "object": "chat.completion", "created": 0,
            "model": body["model"],
            "choices": [{"index": 0, "finish_reason": "stop", "message": {
                "role": "assistant",
                "content": answer(body["model"], system, question)}}],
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
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8092
    print(f"Mock models on http://127.0.0.1:{port}/v1 (Ctrl+C to stop)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
