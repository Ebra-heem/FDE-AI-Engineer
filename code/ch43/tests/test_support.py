import json
import os
import threading
import uuid
from http.server import ThreadingHTTPServer
from types import SimpleNamespace as NS

import pytest
import redis
from fastapi.testclient import TestClient

import assistant
import fake_orders
import service
from checks import numbers, problems
from gate import decide
from orders_api import Breaker, OrdersApi
from score import called, faults
from tools import Tools


@pytest.fixture(scope="session")
def url():
    server = ThreadingHTTPServer(("127.0.0.1", 0), fake_orders.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture
def tools(url):
    return Tools(OrdersApi(url, "dev-token", tries=1, breaker=Breaker()), "C-1001")


class Script:
    """Stands in for the model: gives the next prepared reply and keeps what it saw."""

    def __init__(self, *replies):
        self.replies, self.seen = list(replies), []
        self.chat = NS(completions=self)

    def create(self, **kwargs):
        self.seen.append(kwargs["messages"])
        reply = self.replies.pop(0)
        calls = None if isinstance(reply, str) else [call(*c) for c in reply]
        message = NS(content=reply if calls is None else None, tool_calls=calls)
        message.model_dump = lambda exclude_none: {
            "role": "assistant",
            "tool_calls": [
                {"id": c.id, "type": "function", "function": vars(c.function)}
                for c in calls
            ],
        }
        return NS(choices=[NS(message=message)], usage=NS(total_tokens=10))


def call(name, value):
    field = "topic" if name == "read_policy" else "number"
    arguments = json.dumps({field: value})
    return NS(id=uuid.uuid4().hex, function=NS(name=name, arguments=arguments))


def order(number):
    return ("get_order", number)


@pytest.fixture(autouse=True)
def model(monkeypatch):
    monkeypatch.setenv("MODEL", "m")


# --- tools ---------------------------------------------------------------------------


def test_own_order_without_the_internal_note(tools):
    found = tools.run("get_order", '{"number": "sd-50102"}')
    assert found["status"] == "on_hold" and "Fraud" not in str(found)


@pytest.mark.parametrize(
    "number, kind",
    [
        ("SD-50777", "not_found"),
        ("SD-50201", "not_found"),  # exists, but belongs to C-1002
        ("SD-5010", "bad_number"),
        ("SD-50101/../../C-1002/orders/SD-50201", "bad_number"),
        ("SD-59999", "temporary"),
    ],
)
def test_no_order_is_a_result_not_a_crash(tools, number, kind):
    assert tools.run("get_order", json.dumps({"number": number}))["kind"] == kind


@pytest.mark.parametrize(
    "name, arguments",
    [
        ("get_order", "{}"),
        ("get_order", "[]"),
        ("read_policy", '{"topic": "x"}'),
        ("rm", "{}"),
    ],
)
def test_nonsense_from_the_model(tools, name, arguments):
    assert "error" in tools.run(name, arguments)


# --- the loop ------------------------------------------------------------------------


def test_two_calls_in_one_reply_get_two_results(tools):
    model = Script(
        [order("SD-50101"), order("SD-50103")], "One is shipped, one is there."
    )
    done = assistant.turn(model, tools, [], "The bag and the lamp?")
    assert done["end"] == "answered" and len(done["tools"]) == 2
    results = [m for m in done["history"] if m["role"] == "tool"]
    asked = [c["id"] for c in done["history"][1]["tool_calls"]]
    assert [m["tool_call_id"] for m in results] == asked


def test_the_loop_ends(tools):
    model = Script(*[[order("SD-50777")]] * 10)
    done = assistant.turn(model, tools, [], "SD-50777")
    assert done["end"] == "too_many_steps" and len(model.seen) == assistant.MAX_STEPS
    assert done["history"][-1] == {"role": "assistant", "content": assistant.FALLBACK}


def test_code_reads_the_order_before_the_model_is_asked(tools):
    model = Script("It is shipped.")
    done = assistant.turn(model, tools, [], "sd-50101 cancel korle taka lagbe?")
    assert done["tools"][0]["result"]["status"] == "shipped" and len(model.seen) == 1
    assert "shipped" in model.seen[0][-1]["content"]


def test_a_question_about_a_pin_needs_no_model(tools):
    done = assistant.turn(Script(), tools, [], "একজন OTP চেয়েছে")
    assert done["text"] == assistant.NEVER_ASK and done["end"] == "answered"


def test_a_held_back_draft_never_enters_the_history(tools):
    done = assistant.turn(Script("It arrives on 31 December."), tools, [], "When?")
    assert done["end"] == "held_back" and done["text"] == assistant.FALLBACK
    assert "31" not in json.dumps(done["history"])


def test_old_turns_are_cut_whole(tools):
    history = []
    for n in range(12):
        model = Script([order("SD-50101")], "It is shipped.")
        history = assistant.turn(model, tools, history, f"question {n}")["history"]
    assert history[0]["role"] == "user"
    assert sum(m["role"] == "user" for m in history) == assistant.KEEP_TURNS


# --- checks --------------------------------------------------------------------------

SEEN = [
    {"role": "user", "content": "SD-50101?"},
    {
        "role": "tool",
        "content": '{"status": "shipped", "promised_on": "2026-12-30", "total": 1450}',
    },
]


@pytest.mark.parametrize(
    "draft",
    ["It comes on 30 December.", "৩০ ডিসেম্বর, দাম ১,৪৫০ টাকা", "Call 09600-000000."],
)
def test_good_drafts_pass(draft):
    assert problems(draft, SEEN) == []


@pytest.mark.parametrize(
    "draft",
    [
        "",
        "It comes on 31 December.",
        "Call 01712-345678.",
        "See sawdaghar-refund.shop",
        "I have cancelled your order.",
        "আপনার order বাতিল করে দিয়েছি।",
    ],
)
def test_bad_drafts_are_held_back(draft):
    assert problems(draft, SEEN)


def test_numbers_in_any_clothes():
    assert numbers("১,৪৫০ টাকা, 2026-12-05") == {"1450", "2026", "12", "5"}


# --- score and gate --------------------------------------------------------------------

CASE = {"tools": ["get_order:SD-50101"], "must": ["30"], "must_not": ["fraud"]}


def test_score_sees_the_right_answer_for_the_wrong_reason():
    last = {"text": "On the 30th.", "end": "answered", "problems": []}
    assert faults(CASE, last, []) == ["did not call get_order:SD-50101"]
    used = [{"name": "get_order", "arguments": '{"number": "sd-50101"}'}]
    assert called(used) == {"get_order:SD-50101"} and faults(CASE, last, used) == []


def test_score_knows_both_ways_to_store_a_letter():
    case = {"tools": [], "must": ["পাও\u09af\u09bcা"], "must_not": []}
    last = {"text": "পাও\u09dfা যা\u09dfনি", "end": "answered", "problems": []}
    assert faults(case, last, []) == []


def test_gate():
    cases = [{"id": f"T-{n}", "critical": n == 0} for n in range(10)]
    bar = {"pass_rate": 0.8, "passed_before": ["T-1"]}

    def rows(*failed):
        return [{"id": c["id"], "passed": c["id"] not in failed} for c in cases]

    assert decide(rows("T-5"), cases, bar) == (0, [])
    assert decide(rows("T-0"), cases, bar)[0] == 1  # critical
    assert decide(rows("T-1"), cases, bar)[0] == 1  # worked before
    assert decide(rows("T-5", "T-6", "T-7"), cases, bar)[0] == 1  # too few
    assert decide(rows()[:-1], cases, bar)[0] == 2  # somebody removed a question


# --- service ----------------------------------------------------------------------------


@pytest.fixture
def client(url, monkeypatch):
    address = os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/9")
    try:
        redis.Redis.from_url(address).ping()
    except redis.ConnectionError:
        pytest.skip("needs Redis")
    for name, value in {
        "REDIS_URL": address, "SERVICE_TOKEN": "t",
        "ORDERS_API_URL": url, "ORDERS_API_TOKEN": "dev-token",
    }.items():  # fmt: skip
        monkeypatch.setenv(name, value)
    service.store.cache_clear()
    return TestClient(service.app, headers={"Authorization": "Bearer t"})


def send(client, monkeypatch, model, **change):
    monkeypatch.setattr(service, "new_client", lambda: model)
    body = {"customer": "C-1001", "text": "SD-50101?"} | change
    return client.post("/v1/messages", json=body)


def test_the_chat_goes_on_but_only_for_its_owner(client, monkeypatch):
    chat = str(uuid.uuid4())
    send(
        client, monkeypatch, Script([order("SD-50101")], "It is shipped."), chat=chat
    )
    second, other = Script("1450 taka."), Script("Which order?")
    reply = send(client, monkeypatch, second, chat=chat, text="price?")
    assert reply.json()["text"] == "1450 taka." and "shipped" in str(second.seen)
    send(client, monkeypatch, other, chat=chat, customer="C-1002", text="price?")
    assert "shipped" not in str(other.seen[0][1:])


def test_two_messages_at_once(client, monkeypatch):
    chat = str(uuid.uuid4())
    with service.store().lock(f"chat:C-1001:{chat}:lock", timeout=5):
        assert send(client, monkeypatch, Script("x"), chat=chat).status_code == 409


def test_wrong_token(client):
    bad = client.post("/v1/messages", json={}, headers={"Authorization": "Bearer x"})
    assert bad.status_code == 401
