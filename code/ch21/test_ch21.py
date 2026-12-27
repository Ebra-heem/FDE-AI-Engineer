import json
from types import SimpleNamespace as NS

import pytest

import desk
from desk import DOWN, TIMEOUT, Desk
from investigator import Limits, Runs, advance, decide, message_for, normal, start
from support import Courier, open_shop, pay_refund


class ScriptedModel:
    """Plays back turns: a string is an answer, a list is a request for tools."""

    def __init__(self, *turns, repeat=False):
        self.turns, self.repeat, self.asked = list(turns), repeat, 0
        self.chat = NS(completions=NS(create=self.create))

    def create(self, messages, **_):
        self.asked += 1
        self.last = json.loads(json.dumps(messages))
        turn = self.turns[0] if self.repeat else self.turns.pop(0)
        if isinstance(turn, Exception):
            raise turn
        calls = None if isinstance(turn, str) else [
            NS(id=f"c{self.asked}-{n}", function=NS(name=name, arguments=json.dumps(args)))
            for n, (name, args) in enumerate(turn)]
        message = NS(content=turn if calls is None else None, tool_calls=calls,
                     model_dump=lambda exclude_none: {"role": "assistant", "tool_calls": "..."})
        return NS(choices=[NS(finish_reason="tool_calls" if calls else "stop", message=message)],
                  usage=NS(total_tokens=100))


ORDER = [("get_order", {"order_id": "SD-30101"})]
TRACK = [("track_parcel", {"tracking_id": "TR-501"})]
REFUND = [("request_refund", {"order_id": "SD-30101", "reason": "late"})]


@pytest.fixture
def shop(monkeypatch):
    monkeypatch.setattr(desk.time, "sleep", lambda seconds: None)
    db = open_shop()
    return NS(db=db, runs=Runs(db), desk=Desk(db, "C-1", Courier()))


def go(shop, model, run=None, limits=Limits()):
    return advance(model, "m", run or start("C-1", "?"), shop.desk, shop.runs, limits)


def results(run):
    return [json.loads(m["content"]) for m in run.messages if m["role"] == "tool"]


def paid(shop):
    return [tuple(row) for row in shop.db.execute("SELECT * FROM refunds")]


@pytest.mark.parametrize("limits, reason", [
    (Limits(steps=3), "steps"), (Limits(tokens=250), "tokens"), (Limits(seconds=0), "seconds")])
def test_limits_stop_loudly(shop, limits, reason):
    run = go(shop, ScriptedModel(ORDER, repeat=True), limits=limits)
    assert (run.status, run.stopped_by, run.answer) == ("stopped", reason, "")
    assert "could not finish" in message_for(run, shop.db)


def test_same_request_runs_twice_at_most(shop):
    run = go(shop, ScriptedModel(TRACK, TRACK, TRACK, TRACK, "ok"))
    assert shop.desk.courier.requests == 2
    assert ["already made" in r.get("error", "") for r in results(run)] == [False, False, True, True]
    assert normal('{"b":1, "a":2}') == normal('{"a": 2,"b": 1}')


def test_short_courier_failure_is_repaired_in_code(shop):
    shop.desk.courier.fail_first = 1
    assert results(go(shop, ScriptedModel(TRACK, "ok")))[0]["status"] == "in_transit"
    shop.desk.courier.fail_first = 99
    assert results(go(shop, ScriptedModel(TRACK, "sorry")))[0]["error"] == DOWN


def test_without_retry_the_model_is_told_to_try_once_more(shop):
    shop.desk.tries, shop.desk.courier.fail_first = 1, 2
    run = go(shop, ScriptedModel(TRACK, TRACK, "sorry"))
    assert [r["error"] for r in results(run)] == [TIMEOUT, DOWN] and run.status == "answered"


def test_refund_waits_for_a_person(shop):
    run = go(shop, ScriptedModel(ORDER, REFUND))
    assert (run.status, paid(shop)) == ("waiting", [])
    assert "with a colleague" in message_for(run, shop.db)
    decide(run, shop.runs, shop.db, "Mita", approve=True)
    assert paid(shop) == [("SD-30101", 1450, "late", "Mita")]
    assert results(run)[-1]["status"] == "refunded"
    assert go(shop, ScriptedModel("Done."), run).answer == "Done."
    with pytest.raises(ValueError):
        decide(run, shop.runs, shop.db, "Mita", approve=True)


def test_customer_sees_the_record_not_the_claim(shop):
    run = go(shop, ScriptedModel([("request_refund", {"order_id": "SD-30102", "reason": "late"})],
                                 "I have refunded you."))
    assert message_for(run, shop.db) == "I have refunded you.\nRefund record for SD-30102: none"
    pay_refund(shop.db, "SD-30102", 980, "late", "Mita")
    assert message_for(run, shop.db).endswith("Refund record for SD-30102: 980 taka")


def test_declined_refund_pays_nothing_and_model_is_told(shop):
    run = go(shop, ScriptedModel(REFUND))
    decide(run, shop.runs, shop.db, "Mita", approve=False)
    assert paid(shop) == [] and "declined" in results(run)[-1]["error"]


def test_every_call_gets_a_result_when_only_one_waits(shop):
    run = go(shop, ScriptedModel(ORDER + REFUND + TRACK))
    assert len(results(run)) == 2 and len(run.waiting) == 1
    decide(run, shop.runs, shop.db, "Mita", approve=True)
    assert {m["tool_call_id"] for m in run.messages if m["role"] == "tool"} == {
        "c1-0", "c1-1", "c1-2"}


def test_run_continues_after_a_crash(shop):
    with pytest.raises(RuntimeError):
        go(shop, ScriptedModel(ORDER, TRACK, RuntimeError("power cut")))
    run_id = shop.db.execute("SELECT run_id FROM runs").fetchone()[0]
    run = shop.runs.load(run_id)
    assert (run.status, run.steps, len(results(run))) == ("running", 2, 2)
    model = ScriptedModel("Still in Cumilla.")
    assert go(shop, model, run).answer == "Still in Cumilla." and model.asked == 1


def test_refund_is_paid_once(shop):
    first = pay_refund(shop.db, "SD-30101", 1450, "late", "Mita")
    again = pay_refund(shop.db, "SD-30101", 1450, "late", "Mita")
    assert (first["status"], again["status"], len(paid(shop))) == ("refunded", "already refunded", 1)


@pytest.mark.parametrize("order, reason, words", [
    ("SD-30102", "late", "only 2 days"), ("SD-30101", "lost", "does not say lost"),
    ("SD-30105", "damaged", "11 days ago"), ("SD-30107", "changed_mind", "electronics"),
    ("SD-30101", "changed_mind", "not delivered"), ("SD-40001", "late", "no such order")])
def test_model_cannot_talk_the_shop_into_a_refund(shop, order, reason, words):
    result = shop.desk.run("request_refund", json.dumps({"order_id": order, "reason": reason}))
    assert words in result["error"]


def test_unknown_parcel_state_blocks_a_refund(shop):
    shop.desk.courier.busy = True
    result = shop.desk.run("request_refund", '{"order_id": "SD-30101", "reason": "late"}')
    assert "has not said" in result["error"]


def test_amount_comes_from_the_shop(shop):
    result = shop.desk.run("request_refund", '{"order_id": "SD-30106", "reason": "changed_mind"}')
    assert result["needs_approval"]["amount"] == 1250 - 120
    more = '{"order_id": "SD-30106", "reason": "changed_mind", "amount": 9000}'
    assert shop.desk.run("request_refund", more)["error"] == "bad arguments"


def test_run_of_another_customer_is_refused(shop):
    with pytest.raises(PermissionError):
        go(shop, ScriptedModel("hi"), start("C-2", "?"))
