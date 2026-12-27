"""A local stand-in for a model API. It contains no model and costs nothing.

Usage: python3 mock_server.py [port]
It returns a fixed reply and pretends to spend 64 reasoning tokens first.
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

REASONING_TOKENS = 64
REPLY = "Hot"


def build_response(request):
    limit = request.get("max_completion_tokens") or 4096
    reasoning = min(REASONING_TOKENS, limit)
    finished = limit > REASONING_TOKENS
    completion = reasoning + (1 if finished else 0)
    prompt = sum(len(m["content"].split()) for m in request["messages"])
    return {
        "id": "chatcmpl-mock",
        "object": "chat.completion",
        "created": 0,
        "model": request["model"],
        "choices": [{
            "index": 0,
            "message": {"role": "assistant", "content": REPLY if finished else ""},
            "finish_reason": "stop" if finished else "length",
        }],
        "usage": {
            "prompt_tokens": prompt,
            "completion_tokens": completion,
            "total_tokens": prompt + completion,
            "completion_tokens_details": {"reasoning_tokens": reasoning},
        },
    }


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/v1/chat/completions":
            return self.reply(404, {"error": {"message": "unknown path"}})
        if not self.headers.get("Authorization", "").startswith("Bearer "):
            return self.reply(401, {"error": {"message": "missing API key"}})
        try:
            size = int(self.headers.get("Content-Length", 0))
            body = build_response(json.loads(self.rfile.read(size)))
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.reply(400, {"error": {"message": "invalid request body"}})
        self.reply(200, body)

    def reply(self, status, body):
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8089
    print(f"Mock API on http://127.0.0.1:{port}/v1 (Ctrl+C to stop)")
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
