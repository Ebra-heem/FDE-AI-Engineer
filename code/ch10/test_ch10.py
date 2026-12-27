import io
import json
import os
import sys
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import psycopg
import pytest

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "ch06"))
import extractor
import native
import run_batch
from llm_client import LLMError, Reply

DAY = date(2026, 12, 26)
MESSAGE = "SD-10233 lamp arrived broken, refund please"
GOOD = {"order_id": "SD-10233", "product": "lamp", "quantity": None, "action": "refund",
        "reason": "damaged", "delivered_on": None, "quote": "arrived broken"}


class FakeClient:
    model = "fake"

    def __init__(self, *replies):
        self.replies, self.calls = list(replies), []

    def chat(self, messages):
        self.calls.append(list(messages))
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        text = reply if isinstance(reply, str) else json.dumps(reply)
        return Reply(text, "stop" if text else "length", "fake", 1, 1, 0, None, 0.1)


def problems(message=MESSAGE, **changes):
    return extractor.check(json.dumps(GOOD | changes), message, DAY)[1]


def test_good_reply_becomes_typed_data():
    record, found = extractor.check(json.dumps(GOOD | {"quantity": 2}), MESSAGE, DAY)
    assert (found, record.quantity, record.order_id) == ([], 2, "SD-10233")


def test_fence_is_removed_but_prose_is_not_accepted():
    text = json.dumps(GOOD)
    assert extractor.check(f"```json\n{text}\n```", MESSAGE, DAY)[0]
    assert extractor.check(f"Here it is: {text}", MESSAGE, DAY)[0] is None


@pytest.mark.parametrize("changes,expected", [
    ({"action": "fix"}, "action"),
    ({"quantity": "2"}, "quantity"),
    ({"quantity": 0}, "quantity"),
    ({"order_id": "10233"}, "order_id"),
    ({"note": "hi"}, "note"),
    ({"order_id": "SD-99999"}, "order_id is not in the message"),
    ({"quote": "it exploded"}, "quote is not copied"),
    ({"delivered_on": "2026-12-20"}, "no full date"),
    ({"delivered_on": "2027-01-02"}, "after the message"),
])
def test_bad_values_are_named(changes, expected):
    assert any(expected in problem for problem in problems(**changes))


def test_missing_key_is_not_the_same_as_null():
    short = {key: value for key, value in GOOD.items() if key != "action"}
    assert "action" in extractor.check(json.dumps(short), MESSAGE, DAY)[1][0]
    assert problems(action=None) == []


def test_bangla_digits_in_the_message_are_understood():
    assert problems(message="SD-১০২৩৩ lamp arrived  broken") == []


def test_repair_quotes_the_exact_error():
    client = FakeClient(GOOD | {"action": "fix"}, GOOD)
    result = extractor.extract(client, MESSAGE, DAY)
    assert (result.record.action, result.attempts) == ("refund", 2)
    assert "action" in client.calls[1][-1]["content"]


def test_attempts_are_bounded():
    client = FakeClient("no", "no", GOOD)
    result = extractor.extract(client, MESSAGE, DAY)
    assert result.record is None and len(client.calls) == 2


@pytest.mark.parametrize("content,refusal,ok,reason", [
    (json.dumps(GOOD), None, True, None),
    (json.dumps(GOOD | {"order_id": "SD-99999"}), None, False, "not in the message"),
    (None, "I cannot help", False, "refused"),
])
def test_native_still_checks_facts_and_refusals(content, refusal, ok, reason):
    parsed = native.ReturnRequest.model_validate_json(content) if content else None
    message = SimpleNamespace(parsed=parsed, refusal=refusal)
    reply = SimpleNamespace(choices=[SimpleNamespace(message=message)])
    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(
        parse=lambda **options: reply)))
    record, found = native.extract_native(client, "m", MESSAGE, DAY)
    assert bool(record) == ok
    assert ok or reason in found[0]


@pytest.fixture
def conn():
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("set TEST_DATABASE_URL to run the database tests")
    with psycopg.connect(url) as connection:
        connection.execute("CREATE SCHEMA test_ch10")
        connection.execute("SET search_path TO test_ch10")
        connection.execute((HERE / "schema.sql").read_text(encoding="utf-8"))
        connection.commit()
        yield connection
        connection.rollback()
        connection.execute("DROP SCHEMA test_ch10 CASCADE")


ITEM = {"id": "M-1", "received_on": "2026-12-26", "text": MESSAGE}


def test_second_run_does_not_pay_or_save_again(conn):
    assert run_batch.run(FakeClient(GOOD), conn, [ITEM], io.StringIO())["saved"] == 1
    client = FakeClient()
    assert run_batch.run(client, conn, [ITEM], io.StringIO())["skipped"] == 1
    assert client.calls == []


def test_failed_message_is_parked_without_its_text(conn):
    rejects = io.StringIO()
    items = [ITEM, ITEM | {"id": "M-2"}]
    counts = run_batch.run(FakeClient(LLMError("timeout", "x"), GOOD), conn, items, rejects)
    assert (counts["rejected"], counts["saved"]) == (1, 1)
    assert json.loads(rejects.getvalue()) == {"id": "M-1", "problems": ["call failed: timeout"]}


def test_auth_failure_stops_the_batch(conn):
    with pytest.raises(LLMError):
        run_batch.run(FakeClient(LLMError("auth", "x")), conn, [ITEM], io.StringIO())


def test_database_refuses_what_the_code_missed(conn):
    row = GOOD | {"message_id": "M-9", "model": "m", "action": "fix"}
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute(run_batch.INSERT, row)
