import asyncio
import json
import os
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace as Obj

import pytest

os.environ.update(MAIN_MODEL="main", SPARE_MODEL="spare", SERVICE_TOKEN="t")

from app import app, get_talk, safe  # noqa: E402
from breaker import Breaker  # noqa: E402
from percentiles import percentile  # noqa: E402
from talk import Failed, Limits, Talk, sentences  # noqa: E402

FAST = Limits(first=0.05, gap=0.05, total=0.4)


class Stream:
    """Yields words; a number in the list is a silence of that many seconds."""

    def __init__(self, script):
        self.script, self.closed = script, False

    async def __aiter__(self):
        for step in self.script:
            if isinstance(step, float):
                await asyncio.sleep(step)
                continue
            text, reason = (None, step[1:]) if step.startswith("#") else (step, None)
            choice = Obj(delta=Obj(content=text), finish_reason=reason)
            yield Obj(choices=[choice])

    def __anext__(self):
        self.it = getattr(self, "it", None) or self.__aiter__()
        return self.it.__anext__()

    async def close(self):
        self.closed = True


def client(**scripts):
    asked, streams = [], []

    async def create(model, **_):
        asked.append(model)
        script = scripts[model]
        if isinstance(script, Exception):
            raise script
        streams.append(Stream(script))
        return streams[-1]

    completions = Obj(create=create)
    return Obj(chat=Obj(completions=completions), asked=asked, streams=streams)


GOOD = ["Two ", "days.", "#stop"]


def run(fake, talk=None):
    talk = talk or Talk(fake, FAST)

    async def collect():
        got = []
        try:
            async for text in talk.answer([]):
                got.append(text)
        except Failed:
            got.append(Failed)
        return got

    return asyncio.run(collect())


def test_good_model_answers_and_the_spare_is_not_asked():
    fake = client(main=GOOD, spare=GOOD)
    assert run(fake) == ["Two ", "days."] and fake.asked == ["main"]


@pytest.mark.parametrize("script", [[1.0, *GOOD], ["#length"], Failed("down")])
def test_before_the_first_word_the_spare_takes_over(script):
    fake = client(main=script, spare=GOOD)
    assert run(fake) == ["Two ", "days."] and fake.asked == ["main", "spare"]


def test_after_the_first_word_nobody_takes_over():
    fake = client(main=["Two ", 1.0, "days."], spare=GOOD)
    assert run(fake) == ["Two ", Failed] and fake.asked == ["main"]
    assert fake.streams[0].closed


def test_slow_drip_meets_the_total_limit():
    drip = [step for _ in range(50) for step in ("a ", 0.03)]
    assert run(client(main=drip, spare=GOOD))[-1] is Failed


def test_a_stream_without_an_end_is_not_a_full_answer():
    assert run(client(main=["Two "], spare=GOOD)) == ["Two ", Failed]


def test_leaving_visitor_closes_the_stream():
    fake = client(main=["Two ", 0.01, "days.", "#stop"], spare=GOOD)

    async def leave():
        answer = Talk(fake, FAST).answer([])
        await anext(answer)
        await answer.aclose()
        await asyncio.sleep(0)

    asyncio.run(leave())
    assert fake.streams[0].closed


def test_breaker_rests_then_lets_one_try():
    now = [0.0]
    breaker = Breaker(failures=2, rest=30, clock=lambda: now[0])
    breaker.bad(), breaker.bad()
    assert not breaker.allows()
    now[0] = 31
    assert breaker.allows() and not breaker.allows()
    breaker.good()
    assert breaker.allows()


def test_breaker_spares_the_next_visitor_the_wait():
    fake = client(main=[1.0], spare=GOOD)
    talk = Talk(fake, FAST)
    for _ in range(5):
        run(fake, talk)
    assert fake.asked.count("main") == 3


def test_sentences_are_whole_and_nothing_is_lost():
    async def collect():
        async def pieces():
            for text in ("It costs 1", ".5 taka. ", "ঠিক আছে", "। Bye"):
                yield text

        return [s async for s in sentences(pieces())]

    assert asyncio.run(collect()) == ["It costs 1.5 taka. ", "ঠিক আছে। ", "Bye"]


def post(fake):
    from fastapi.testclient import TestClient

    app.dependency_overrides[get_talk] = lambda: Talk(fake, FAST)
    reply = TestClient(app).post(
        "/v1/answers/stream",
        json={"question": "?"},
        headers={"Authorization": "Bearer t"},
    )
    blocks = [b.split("\n") for b in reply.text.strip().split("\n\n")]
    return [(name[7:], json.loads(data[6:])) for name, data in blocks]


def test_events_end_with_done():
    assert post(client(main=GOOD, spare=GOOD))[-1] == ("done", {})


def test_a_strange_phone_number_never_leaves():
    script = ["We deliver. ", "Call 0170", "0-000000 ", "now. ", "Bye.", "#stop"]
    events = post(client(main=script, spare=GOOD))
    assert [name for name, _ in events] == ["text", "replace"]
    assert "000000" not in json.dumps(events)
    assert safe("Call 09600-000333.")


def test_percentile_is_a_real_value_from_the_list():
    assert percentile([1, 2, 3, 4, 100], 50) == 3
    assert percentile([1, 2, 3, 4, 100], 99) == 100


DB = os.environ.get("TEST_DATABASE_URL")


@pytest.mark.skipif(not DB, reason="set TEST_DATABASE_URL to an empty test database")
def test_twenty_tries_one_refund():
    import psycopg

    from once import OtherRequest, once

    with psycopg.connect(DB, autocommit=True) as db:
        db.execute("DROP TABLE IF EXISTS done_actions, refunds")
        db.execute(open("once.sql").read())
        db.execute("CREATE TABLE refunds (order_no text, taka int)")

    def one_try(_):
        with psycopg.connect(DB, autocommit=True) as db:

            def refund(data):
                db.execute("INSERT INTO refunds VALUES (%(order)s, %(taka)s)", data)
                return {"paid": data["taka"]}

            return once(
                db, "SD-10233:refund", {"order": "SD-10233", "taka": 850}, refund
            )

    with ThreadPoolExecutor(20) as pool:
        assert list(pool.map(one_try, range(20))) == [{"paid": 850}] * 20
    with psycopg.connect(DB, autocommit=True) as db:
        assert db.execute("SELECT count(*) FROM refunds").fetchone() == (1,)
        with pytest.raises(OtherRequest):
            once(db, "SD-10233:refund", {"order": "SD-10233", "taka": 9}, dict)
