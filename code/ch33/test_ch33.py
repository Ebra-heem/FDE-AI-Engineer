import os
from datetime import datetime

import pytest
import redis

import budget as budget_module
from budget import Budget, OverBudget
from cache import cache_key, public, tidy
from desk import BUSY, DOWN, Desk
from model import NotSent, Reply, Unknown
from money import cost, most
from router import pick

URL = os.environ.get("TEST_REDIS_URL", "redis://127.0.0.1:6379/15")


@pytest.fixture
def client():
    client = redis.Redis.from_url(URL, decode_responses=True)
    try:
        client.flushdb()  # database 15 is for tests only
    except redis.ConnectionError:
        pytest.skip("Redis is not running")
    return client


def fake(level="easy", fail=None):
    calls = []

    def call(name, system, user, max_output, schema=None):
        calls.append(name)
        if fail:
            raise fail("no")
        text = '{"level": "%s"}' % level if schema else "An answer."
        return Reply(text, input=1000, output=100)

    call.calls = calls
    return call


def test_cached_tokens_cost_less_and_the_bill_is_rounded_up():
    assert cost("small", 1000, 100) == 450
    assert cost("small", 1000, 100, cached=900) == 30 + 27 + 150
    assert cost("small", 1, 0) == 1


def test_wrong_counts_are_an_error():
    with pytest.raises(ValueError):
        cost("small", 100, 10, cached=200)


def test_estimate_is_above_the_real_cost():
    assert most("small", "a" * 4000, 100) > cost("small", 1000, 100)


def test_last_place_goes_to_one_worker_only(client):
    guard = Budget(client, {"all": 100, "chat": 100}, alert=lambda text: None)
    guard.reserve("chat", 60)
    with pytest.raises(OverBudget):
        guard.reserve("chat", 60)
    assert guard.used() == 60


def test_a_feature_limit_does_not_touch_the_total(client):
    guard = Budget(client, {"all": 100, "chat": 50, "night": 50}, alert=str)
    with pytest.raises(OverBudget):
        guard.reserve("night", 60)
    assert guard.used() == 0
    guard.reserve("chat", 50)


def test_one_alert_a_day_for_each_limit(client):
    alerts = []
    guard = Budget(client, {"all": 100, "chat": 100}, alert=alerts.append)
    guard.reserve("chat", 90)
    for _ in range(5):
        with pytest.raises(OverBudget):
            guard.reserve("chat", 20)
    assert len(alerts) == 2  # 80% and full


def test_a_call_over_midnight_is_paid_on_its_own_day(client, monkeypatch):
    class Clock(datetime):
        day = 27

        @classmethod
        def now(cls, zone=None):
            return cls(2026, 12, cls.day, 23, 59, tzinfo=zone)

    monkeypatch.setattr(budget_module, "datetime", Clock)
    guard = Budget(client, {"all": 100, "chat": 100})
    hold = guard.reserve("chat", 50)
    Clock.day = 28
    guard.settle(hold, 30)
    assert guard.used() == 0
    Clock.day = 27
    assert guard.used() == 30


def test_same_question_in_other_clothes():
    assert tidy("  Where is  the hub?! ") == "where is the hub"
    assert cache_key("৩ কেজি কত?") == cache_key("3 কেজি কত")
    assert cache_key("কবে হ\u09df?") == cache_key("কবে হ\u09af\u09bc?")


def test_key_changes_with_what_the_answer_depends_on():
    old, new = cache_key("Hub?", rules="1"), cache_key("Hub?", rules="2")
    assert old != new


@pytest.mark.parametrize(
    "text", ["Where is my parcel?", "DT-48213 kothay", "আমার টাকা"]
)
def test_personal_questions_are_not_shared(text):
    assert not public(text)


def test_second_visitor_is_served_from_the_cache(client):
    call = fake()
    desk = Desk(client, call)
    assert desk.answer("Do you deliver on Friday?")["from"] == "small"
    assert desk.answer("do you deliver on friday")["from"] == "cache"
    assert call.calls == ["small", "small"]  # router and answer, once


def test_a_broken_label_goes_up():
    assert pick("?", lambda *a: Reply("maybe easy", 1, 1)) == "large"


def test_full_budget_is_said_aloud_and_makes_no_call(client):
    call = fake()
    desk = Desk(client, call)
    desk.budget.limits["help_desk"] = 1
    assert desk.answer("Open today?") == {"text": BUSY, "from": "budget"}
    assert call.calls == []


@pytest.mark.parametrize("fail, kept", [(NotSent, False), (Unknown, True)])
def test_money_stays_reserved_only_when_the_bill_is_unknown(client, fail, kept):
    desk = Desk(client, fake(fail=fail))
    assert desk.answer("Open today?")["text"] == DOWN
    assert (desk.budget.used() > 0) == kept
    assert not list(client.scan_iter("answer:*"))  # an error is never cached
