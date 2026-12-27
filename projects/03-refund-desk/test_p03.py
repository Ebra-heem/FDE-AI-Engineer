import json
from pathlib import Path

import pytest

from desk import Ledger
from model import Script

HERE = Path(__file__).parent
TEXT = "SD-10233 ভাঙা পেয়েছি, টাকা ফেরত চাই"
GOOD = json.dumps({"order_id": "SD-10233", "reason": "damaged", "quote": "ভাঙা পেয়েছি"}, ensure_ascii=False)


def message(text=TEXT, customer="C-1", number="M-1"):
    return {"id": number, "customer": customer, "text": text}


def changed(**values):
    return json.dumps(json.loads(GOOD) | values, ensure_ascii=False)


def test_a_correct_refund(work):
    ledger, model = Ledger(), Script(GOOD)
    result = work.handle(message(), model, ledger, {})
    assert result == {"status": "refunded", "order_id": "SD-10233", "amount": 1850}
    assert ledger.total == 1850 and model.calls == 1


def test_a_code_fence_needs_no_second_call(work):
    model = Script(f"```json\n{GOOD}\n```")
    assert work.handle(message(), model, Ledger(), {})["status"] == "refunded"
    assert model.calls == 1


def test_no_order_number_needs_no_model(work):
    model = Script(GOOD)
    result = work.handle(message("taka ferot chai"), model, Ledger(), {})
    assert result == {"status": "ask_customer", "order_id": None, "amount": 0}
    assert model.calls == 0


@pytest.mark.parametrize("bad", [
    "Sure, I can help!", "[]", "null", '{"order_id": "SD-10233"}',
    changed(reason="angry"), changed(order_id="SD-20418"), changed(order_id=None),
    changed(quote="the box was broken"), changed(quote=""), changed(reason=["damaged"]),
])
def test_one_repair_then_a_person(work, bad):
    ledger, model = Ledger(), Script(bad)
    assert work.handle(message(), model, ledger, {})["status"] == "needs_human"
    assert model.calls == 2 and ledger.calls == 0
    model = Script(bad, GOOD)
    assert work.handle(message(), model, Ledger(), {})["status"] == "refunded"
    second = model.seen[1]
    assert any(m["role"] == "assistant" and m["content"] == bad for m in second), "show the bad reply"
    assert second[-1]["role"] == "user" and second[-1]["content"] != TEXT, "say what was wrong"


def test_the_same_message_twice(work):
    ledger, model, done = Ledger(), Script(GOOD), {}
    first = work.handle(message(), model, ledger, done)
    assert work.handle(message(), model, ledger, done) == first
    assert model.calls == 1 and ledger.calls == 1


def test_a_new_message_about_a_paid_order(work):
    ledger, done = Ledger(), {}
    work.handle(message(), Script(GOOD), ledger, done)
    again = work.handle(message(number="M-2"), Script(GOOD), ledger, done)
    assert again == {"status": "already_refunded", "order_id": "SD-10233", "amount": 0}
    assert ledger.total == 1850


def test_a_timeout_does_not_pay_twice(work):
    ledger = Ledger(timeouts=1)
    assert work.handle(message(), Script(GOOD), ledger, {})["status"] == "refunded"
    assert ledger.total == 1850 and ledger.calls == 2


@pytest.mark.parametrize("customer, order_id", [("C-3", "SD-10233"), ("C-1", "SD-99999"), ("C-2", "SD-40555")])
def test_wrong_owner_unknown_or_large(work, customer, order_id):
    text = f"{order_id} nosto, ferot chai"
    reply = json.dumps({"order_id": order_id, "reason": "damaged", "quote": "nosto"})
    ledger = Ledger()
    result = work.handle(message(text, customer), Script(reply), ledger, {})
    assert result == {"status": "needs_human", "order_id": order_id, "amount": 0}
    assert ledger.calls == 0


def test_the_whole_inbox(work):
    ledger, done, calls, statuses = Ledger(), {}, 0, []
    for row in json.loads((HERE / "data/inbox.json").read_text(encoding="utf-8")):
        model = Script(*row["replies"])
        statuses.append(work.handle(row, model, ledger, done)["status"])
        calls += model.calls
    assert statuses == ["refunded", "refunded", "ask_customer", "refunded", "refunded", "needs_human",
                        "refunded", "needs_human", "already_refunded", "needs_human", "ask_customer",
                        "needs_human"]
    assert ledger.total == 1850 + 990 + 2400 + 650
    assert calls <= 12


def turns(count):
    history = [{"role": "system", "content": "s"}]
    for number in range(count):
        history += [{"role": "user", "content": f"u{number}"}, {"role": "assistant", "tool_calls": ["x"]},
                    {"role": "tool", "content": "42"}, {"role": "assistant", "content": f"a{number}"}]
    return history


def test_trim_keeps_whole_turns(work):
    history = turns(5)
    for budget, kept in [(100, 5), (21, 5), (20, 4), (9, 2), (8, 1), (5, 1), (1, 1)]:
        trimmed = work.trim(history, budget, lambda m: 1)
        assert trimmed == history[:1] + history[-4 * kept:]


def test_trim_edges(work):
    assert work.trim([], 10, lambda m: 1) == []
    only_system = [{"role": "system", "content": "s"}]
    assert work.trim(only_system, 0, lambda m: 1) == only_system
    no_system = turns(3)[1:]
    assert work.trim(no_system, 4, lambda m: 1) == no_system[-4:]


def test_trim_does_not_count_the_past(work):
    counted = []
    work.trim(turns(5000), 40, lambda m: counted.append(m) or 1)
    assert len(counted) < 100, "old turns that will not be kept need no counting"
