import json
import math
import time
from pathlib import Path

from make_data import make
from tokens import count_tokens

HERE = Path(__file__).parent
LIMITS = dict(instruction_tokens=300, limit=2000, reply_tokens=40)
ROOM = 1700


def check(notices, result):
    """Nothing lost, nothing sent twice, nothing over the limit. Returns the fewest possible batches."""
    sent = [i for batch in result["batches"] for i in batch]
    everything = sent + list(result["same_as"]) + result["too_long"]
    assert sorted(everything) == sorted(n["id"] for n in notices)
    size = {n["id"]: count_tokens(n["body"]) + 40 for n in notices}
    assert all(batch for batch in result["batches"]), "an empty request costs money too"
    assert all(sum(size[i] for i in batch) <= ROOM for batch in result["batches"])
    return math.ceil(sum(size[i] for i in sent) / ROOM)


def test_the_real_notices(work):
    notices = json.loads((HERE / "data/notices.json").read_text(encoding="utf-8"))
    result = work.plan(notices, **LIMITS)
    fewest = check(notices, result)
    assert result["too_long"] == ["N-00101"]
    assert len(result["batches"]) <= fewest + 1


def test_repeats_point_to_the_first_one(work):
    notices = [{"id": "a", "body": "ক্লাস বন্ধ"}, {"id": "b", "body": " ক্লাস   বন্ধ\n"},
               {"id": "c", "body": "ক্লাস খোলা"}]
    result = work.plan(notices, **LIMITS)
    assert result["same_as"] == {"b": "a"}
    assert sorted(result["batches"][0]) == ["a", "c"]


def test_exactly_full_is_allowed(work):
    body = "x" * ((ROOM - 40 - 1) * 4)
    assert work.plan([{"id": "a", "body": body}], **LIMITS)["batches"] == [["a"]]
    assert work.plan([{"id": "a", "body": body + "xxxx"}], **LIMITS)["too_long"] == ["a"]


def test_no_notices(work):
    assert work.plan([], **LIMITS) == {"batches": [], "same_as": {}, "too_long": []}


def test_order_of_arrival_must_not_waste_room(work):
    # small ones first is the unlucky order: 6 + 6 + 6 requests are not needed
    sizes = [250] * 6 + [580] * 6 + [860] * 6
    notices = [{"id": str(i), "body": f"{i:04d}" + "x" * ((s - 41) * 4 - 4)}
               for i, s in enumerate(sizes)]
    result = work.plan(notices, **LIMITS)
    check(notices, result)
    assert len(result["batches"]) == 6


def test_fifty_thousand_notices_stay_fast(work):
    notices = make(50_000, seed=1)
    for number, notice in enumerate(notices):
        notice["body"] += f" ({number})"  # all different
    started = time.perf_counter()
    result = work.plan(notices, **LIMITS)
    seconds = time.perf_counter() - started
    check(notices, result)
    assert seconds < 3, f"took {seconds:.1f} s: do you look at every batch for every notice?"
