import json
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path

import openai
import pytest

HERE = Path(__file__).parent
sys.path.append(str(HERE.parent / "ch06"))  # after this folder: both have a mock_server
import assistant
import mock_server
import responses_assistant
import shop
import toolbox as tb


@pytest.fixture
def box():
    return tb.Toolbox(shop.open_shop(), "C-1")


@pytest.fixture(scope="module")
def client():
    server = ThreadingHTTPServer(("127.0.0.1", 0), mock_server.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield openai.OpenAI(base_url=f"http://127.0.0.1:{server.server_port}/v1", api_key="k")
    server.shutdown()


def ask(client, box, question):
    messages = [{"role": "user", "content": question}]
    return assistant.ask(client, "mock", box, messages), messages


def test_own_order_is_visible_and_others_are_not(box):
    assert box.run("get_order_status", '{"order_id": "SD-10233"}')["status"] == "on_the_way"
    other = box.run("get_order_status", '{"order_id": "SD-20418"}')
    missing = box.run("get_order_status", '{"order_id": "SD-99999"}')
    assert other == missing == {"error": "order not found"}


@pytest.mark.parametrize("name,arguments,error", [
    ("drop_tables", "{}", "unknown tool"),
    ("get_order_status", "{}", "bad arguments"),
    ("get_order_status", '{"order_id": "10233"}', "bad arguments"),
    ("get_order_status", '{"order_id": "SD-10', "bad arguments"),
    ("get_order_status", '{"order_id": "SD-20418", "customer_id": "C-2"}', "bad arguments"),
])
def test_bad_requests_become_errors_not_crashes(box, name, arguments, error):
    assert box.run(name, arguments)["error"] == error


def test_internal_failure_is_hidden_from_the_model(box):
    box.db.close()
    result = box.run("list_my_orders", "{}")
    assert result == {"error": "the tool failed, do not guess the answer"}


def test_write_waits_for_the_customer(box):
    arguments = '{"order_id": "SD-10290"}'
    assert "waiting" in box.run("cancel_order", arguments)["status"]
    box.run("cancel_order", arguments)  # asked twice, still one button
    assert len(box.pending) == 1
    assert shop.get_order(box.db, "C-1", "SD-10290")["status"] == "packing"
    assert box.confirm(0)["status"] == "cancelled"


def test_cancel_is_idempotent_and_guarded():
    db = shop.open_shop()
    first = shop.cancel_order(db, "C-1", "SD-10290")
    assert first == shop.cancel_order(db, "C-1", "SD-10290")
    assert "on_the_way" in shop.cancel_order(db, "C-1", "SD-10233")["error"]
    assert shop.cancel_order(db, "C-2", "SD-10233") == {"error": "order not found"}


def test_definitions_are_strict_and_hide_the_customer_id():
    for tool in tb.definitions():
        function = tool["function"]
        assert function["strict"] is True
        assert function["parameters"]["additionalProperties"] is False
    assert "customer_id" not in json.dumps([t["function"]["parameters"] for t in tb.definitions()])


def test_two_calls_in_one_reply_get_two_results(client, box):
    answer, messages = ask(client, box, "Status of SD-10233 and SD-10290?")
    asked = [call["id"] for call in messages[1]["tool_calls"]]
    answered = [m["tool_call_id"] for m in messages if m["role"] == "tool"]
    assert asked == answered == ["call_1", "call_2"]
    assert answer.stopped_by == "done"


def test_plain_text_needs_no_tool(client, box):
    answer, messages = ask(client, box, "hi")
    assert answer.stopped_by == "done" and len(messages) == 2


def test_endless_requests_are_stopped(client, box):
    answer, messages = ask(client, box, "loop")
    assert answer == assistant.Answer(assistant.SORRY, "too many rounds")
    assert sum(m["role"] == "tool" for m in messages) == assistant.MAX_ROUNDS


def test_tool_limit_still_answers_every_call(client, box, monkeypatch):
    monkeypatch.setattr(assistant, "MAX_TOOL_CALLS", 1)
    _, messages = ask(client, box, "Status of SD-10233 and SD-10290?")
    results = [m["content"] for m in messages if m["role"] == "tool"]
    assert len(results) == 2 and "tool limit reached" in results[1]


def test_responses_loop_gives_the_same_answer(client, box):
    question = "Status of SD-10233 and SD-20418?"
    chat, _ = ask(client, box, question)
    items = [{"role": "user", "content": question}]
    assert responses_assistant.ask(client, "mock", box, items) == chat
