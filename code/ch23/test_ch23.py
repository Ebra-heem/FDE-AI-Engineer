import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from orders_api import ApiProblem, Breaker, OrdersApi
from support_agent import get_order

ORDER = {
    "number": "SD-50101",
    "item": "school bag",
    "total": 1450,
    "status": "shipped",
    "promised_on": "2026-12-28",
    "delivery_address": "Mirpur",
    "internal_note": "secret note",
}


@pytest.fixture
def server(monkeypatch):
    """A tiny API: every request takes the next prepared answer."""
    monkeypatch.setattr("time.sleep", lambda seconds: None)

    class Handler(BaseHTTPRequestHandler):
        answers: list = []
        seen: list = []

        def do_GET(self):
            self.seen.append((self.path, dict(self.headers)))
            status, body = self.answers.pop(0)
            self.send_response(status)
            if status == 302:
                self.send_header("Location", body)
                body = ""
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, *args):
            pass

    http = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    Handler.url = f"http://127.0.0.1:{http.server_port}/api"
    yield Handler
    http.shutdown()
    http.server_close()


GOOD = (200, json.dumps({"data": ORDER}))
DOWN = (503, "down")


def problem(api, number="SD-50101") -> str:
    with pytest.raises(ApiProblem) as caught:
        api.order("C-1001", number)
    return caught.value.kind


def test_only_useful_fields_come_back(server):
    server.answers[:] = [GOOD]
    order = OrdersApi(server.url, "t").order("C-1001", "SD-50101")
    assert set(order) == {"number", "item", "total", "status", "promised_on"}
    headers = server.seen[-1][1]
    assert headers["Authorization"] == "Bearer t"
    assert headers["Accept"] == "application/json"


@pytest.mark.parametrize(
    "number", ["../../C-1002/orders/SD-50201", "SD-50101?x=1", ""]
)
def test_strange_numbers_never_reach_the_api(server, number):
    server.seen.clear()
    assert problem(OrdersApi(server.url, "t"), number) == "bad_number"
    assert server.seen == []


def test_one_temporary_failure_is_repaired(server):
    server.answers[:] = [DOWN, GOOD]
    assert OrdersApi(server.url, "t").order("C-1001", "SD-50101")["total"] == 1450


@pytest.mark.parametrize(
    "answer, kind",
    [
        ((404, "{}"), "not_found"),
        ((401, "{}"), "refused"),
        ((302, "http://127.0.0.1:1/steal"), "refused"),
        ((200, "<html>maintenance</html>"), "unexpected_answer"),
        ((200, "[]"), "unexpected_answer"),
        ((200, '{"data": {"number": "SD-99999"}}'), "unexpected_answer"),
    ],
)
def test_other_failures_are_not_repeated(server, answer, kind):
    server.seen.clear()
    server.answers[:] = [answer]
    assert problem(OrdersApi(server.url, "t")) == kind
    assert len(server.seen) == 1


def test_nobody_listening():
    assert problem(OrdersApi("http://127.0.0.1:9/api", "t", tries=1)) == "temporary"


def test_breaker_stops_calls_and_tries_again_later(server):
    now = [0.0]
    breaker = Breaker(limit=2, rest=30, clock=lambda: now[0])
    api = OrdersApi(server.url, "t", tries=1, breaker=breaker)
    server.answers[:] = [DOWN, DOWN, GOOD]
    assert [problem(api) for _ in range(3)] == ["temporary"] * 2 + ["breaker_open"]
    now[0] = 31
    assert api.order("C-1001", "SD-50101")["status"] == "shipped"
    assert breaker.failures == 0


def test_not_found_does_not_open_the_breaker(server):
    server.answers[:] = [(404, "{}")] * 5
    api = OrdersApi(server.url, "t")
    assert {problem(api) for _ in range(5)} == {"not_found"}


def test_token_needs_https():
    with pytest.raises(ValueError):
        OrdersApi("http://shop.example/api", "t")


def test_model_sees_neither_token_nor_status_code(server):
    server.answers[:] = [(401, "{}")]
    text = get_order(
        OrdersApi(server.url, "my-token"), "C-1001", '{"number":"SD-50101"}'
    )
    assert "my-token" not in text and "401" not in text
    assert "cannot be reached" in text


@pytest.mark.parametrize("arguments", ["{broken", "{}", "[]"])
def test_bad_arguments_from_the_model(server, arguments):
    assert "number" in get_order(OrdersApi(server.url, "t"), "C-1001", arguments)
