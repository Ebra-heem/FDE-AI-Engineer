"""A scripted model that asks for tools. It understands only a few questions.

Usage: python mock_server.py [port]     (serves chat/completions and responses)
"""
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def decide(question, results):
    """Return ("tools", [(name, arguments)]) or ("text", answer)."""
    ids = re.findall(r"SD-[0-9]+", question)
    lower = question.lower()
    if "loop" in lower:
        return "tools", [("list_my_orders", {})]
    if not results:
        if "cancel" in lower:
            return "tools", [("cancel_order", {"order_id": ids[0]})]
        if ids:
            return "tools", [("get_order_status", {"order_id": i}) for i in ids]
        if "order" in lower or "parcel" in lower:
            return "tools", [("list_my_orders", {})]
        return "text", "Hello! Ask me about your order."
    parts = []
    for result in results:
        if "orders" in result:
            parts += [f"{o['order_id']} ({o['item']}) is {o['status']}" for o in result["orders"]]
        elif "error" in result:
            parts.append(f"Problem: {result['error']}")
        elif "expected_on" in result:
            parts.append(f"{result['order_id']} is {result['status']}, "
                         f"expected {result['expected_on']}")
        else:
            parts.append("Please press Confirm on your screen")
    return "text", ". ".join(parts) + "."


def chat(body):
    messages = body["messages"]
    results = [json.loads(m["content"]) for m in messages if m["role"] == "tool"]
    question = next(m["content"] for m in reversed(messages) if m["role"] == "user")
    kind, value = decide(question, results)
    message = {"role": "assistant", "content": value if kind == "text" else None}
    if kind == "tools":
        message["tool_calls"] = [
            {"id": f"call_{len(results) + n}", "type": "function",
             "function": {"name": name, "arguments": json.dumps(args)}}
            for n, (name, args) in enumerate(value, start=1)]
    return {"id": "mock", "object": "chat.completion", "created": 0, "model": body["model"],
            "choices": [{"index": 0, "message": message,
                         "finish_reason": "stop" if kind == "text" else "tool_calls"}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}}


def responses(body):
    items = body["input"]
    results = [json.loads(i["output"]) for i in items if i.get("type") == "function_call_output"]
    question = next(i["content"] for i in items if i.get("role") == "user")
    kind, value = decide(question, results)
    if kind == "text":
        output = [{"id": "msg_1", "type": "message", "role": "assistant", "status": "completed",
                   "content": [{"type": "output_text", "text": value, "annotations": []}]}]
    else:
        output = [{"id": f"fc_{n}", "type": "function_call", "status": "completed",
                   "call_id": f"call_{len(results) + n}", "name": name,
                   "arguments": json.dumps(args)}
                  for n, (name, args) in enumerate(value, start=1)]
    return {"id": "resp_1", "object": "response", "created_at": 0, "model": body["model"],
            "status": "completed", "output": output, "tools": [], "tool_choice": "auto",
            "parallel_tool_calls": True}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        reply = responses(body) if self.path.endswith("/responses") else chat(body)
        data = json.dumps(reply, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8094
    print(f"Mock model on http://127.0.0.1:{port}/v1 (Ctrl+C to stop)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
