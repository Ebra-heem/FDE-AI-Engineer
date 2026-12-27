"""A local stand-in for a model API, with failures you can choose.

Usage: python mock_server.py [port]
Choose the behaviour with the model name:
  mock-ok      answers at once
  mock-busy    returns 429 on every odd request, then answers
  mock-broke   returns 429 with a billing code
  mock-down    always returns 503
  mock-slow    waits 3 seconds before answering
  mock-length  runs out of output tokens before writing anything
It contains no model: replies are fixed text.
"""
import itertools
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

COUNTER = itertools.count(1)


def words(text):
    return len(text.split())


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        number = next(COUNTER)
        self.request_id = f"req-mock-{number}"
        size = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(size)
        if self.headers.get("Authorization", "") in ("", "Bearer ", "Bearer bad-key"):
            return self.fail(401, "invalid_api_key")
        try:
            body = json.loads(raw)
            model = body["model"]
            if self.path == "/v1/chat/completions":
                texts = [m["content"] for m in body["messages"]]
            elif self.path == "/v1/responses":
                texts = [body.get("instructions") or "", body["input"]]
            else:
                return self.fail(404, "unknown_path")
        except (ValueError, KeyError, TypeError):
            return self.fail(400, "invalid_body")

        if model == "mock-busy" and number % 2 == 1:
            return self.fail(429, "rate_limit_exceeded", {"Retry-After": "1"})
        if model == "mock-broke":
            return self.fail(429, "credit_balance_exhausted", {"x-should-retry": "false"})
        if model == "mock-down":
            return self.fail(503, "server_is_overloaded")
        if model == "mock-slow":
            time.sleep(3)

        cut = model == "mock-length"
        answer = "" if cut else f"Mock answer to: {texts[-1]}"
        used_in, used_out = sum(map(words, texts)), 50 if cut else words(answer)
        if self.path == "/v1/responses":
            return self.send(200, responses_body(model, answer, used_in, used_out))
        self.send(200, {
            "id": "chatcmpl-mock", "object": "chat.completion", "created": 0,
            "model": model,
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": answer},
                "finish_reason": "length" if cut else "stop",
            }],
            "usage": {
                "prompt_tokens": used_in, "completion_tokens": used_out,
                "total_tokens": used_in + used_out,
                "completion_tokens_details": {"reasoning_tokens": 50 if cut else 0},
            },
        })

    def fail(self, status, code, headers=None):
        self.send(status, {"error": {"message": code, "type": "mock", "code": code}},
                  headers)

    def send(self, status, body, headers=None):
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("x-request-id", self.request_id)
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass  # the client gave up waiting

    def log_message(self, *args):
        pass


def responses_body(model, answer, used_in, used_out):
    return {
        "id": "resp-mock", "object": "response", "created_at": 0, "model": model,
        "status": "completed", "parallel_tool_calls": True, "tool_choice": "auto",
        "tools": [],
        "output": [{
            "id": "msg-mock", "type": "message", "role": "assistant",
            "status": "completed",
            "content": [{"type": "output_text", "text": answer, "annotations": []}],
        }],
        "usage": {
            "input_tokens": used_in, "output_tokens": used_out,
            "total_tokens": used_in + used_out,
            "input_tokens_details": {"cached_tokens": 0},
            "output_tokens_details": {"reasoning_tokens": 0},
        },
    }


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8089
    print(f"Mock API on http://127.0.0.1:{port}/v1 (Ctrl+C to stop)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
