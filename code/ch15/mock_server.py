"""A stand-in for a model API. It contains no model: every reply follows a fixed rule.

Usage: python mock_server.py [port]
Choose the behaviour with the model name:
  mock-first   repeats the first passage it was given
  mock-none    always says NOT_IN_DOCUMENTS
  mock-invent  always gives a number that is in no passage
  mock-down    always returns 503
Rewrite requests get the first line of the conversation plus the last message.
"""
import html
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def reply_to(model: str, system: str, user: str) -> str:
    if system.startswith("Rewrite"):
        first = re.search(r"^user: (.*)$", user, re.M)[1]
        return f"{first} {user.rsplit('Last message: ', 1)[1]}"
    if model == "mock-none":
        return "NOT_IN_DOCUMENTS"
    if model == "mock-invent":
        return "The fine is 750 taka per day."
    return html.unescape(re.search(r'<passage id="[^"]*">(.*?)</passage>', user, re.S)[1])


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if body["model"] == "mock-down":
            return self.send(503, {"error": {"message": "overloaded", "code": "overloaded"}})
        system, user = (message["content"] for message in body["messages"])
        text = reply_to(body["model"], system, user)
        used_in, used_out = len((system + user).split()), len(text.split())
        self.send(200, {
            "id": "mock", "object": "chat.completion", "created": 0, "model": body["model"],
            "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": text}}],
            "usage": {"prompt_tokens": used_in, "completion_tokens": used_out,
                      "total_tokens": used_in + used_out}})

    def send(self, status: int, body: dict) -> None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8089
    print(f"Mock API on http://127.0.0.1:{port}/v1 (Ctrl+C to stop)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
