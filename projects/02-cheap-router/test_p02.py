import json
import random
import time
from pathlib import Path

import pytest

from models import FakeModel, OutOfCredit, RateLimited

HERE = Path(__file__).parent


def read(name):
    lines = (HERE / f"data/{name}.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def tuning_rows():
    small, large = FakeModel("small", 1), FakeModel("large", 12)
    rows = []
    for item in read("tune"):
        label, confidence = small(item["text"])
        rows.append({"small": label, "confidence": confidence,
                     "large": large(item["text"])[0], "gold": item["label"]})
    return rows


def slow_but_sure(rows, target):
    """Try every threshold. Correct, and far too slow for many rows."""
    best = None
    for threshold in sorted({r["confidence"] for r in rows} | {float("inf")}, reverse=True):
        right = sum((r["small"] if r["confidence"] >= threshold else r["large"]) == r["gold"] for r in rows)
        if right >= target * len(rows) - 1e-9:
            best = threshold
    return best


def random_rows(count, seed, digits=2):
    rng = random.Random(seed)
    return [{"small": rng.choice("ab"), "confidence": round(rng.random(), digits),
             "large": rng.choice("aab"), "gold": "a"} for _ in range(count)]


def test_threshold_agrees_with_trying_everything(work):
    for seed in range(60):
        rows = random_rows(25, seed, digits=1)
        for target in (0.4, 0.6, 0.8):
            assert work.choose_threshold(rows, target) == slow_but_sure(rows, target)


def test_threshold_may_be_impossible(work):
    rows = [{"small": "b", "confidence": 0.9, "large": "b", "gold": "a"}]
    assert work.choose_threshold(rows, 0.5) is None


def test_threshold_is_fast(work):
    rows = random_rows(100_000, 1, digits=6)
    started = time.perf_counter()
    work.choose_threshold(rows, 0.6)
    assert time.perf_counter() - started < 3, "do you recount every row for every threshold?"


def test_live_messages_are_good_and_cheap(work):
    threshold = work.choose_threshold(tuning_rows(), 0.95)
    live = read("live")
    small, large = FakeModel("small", 1), FakeModel("large", 12)
    labels = work.classify_all([m["text"] for m in live], small, large, threshold, lambda s: None)
    accuracy = sum(a == m["label"] for a, m in zip(labels, live, strict=True)) / len(live)
    assert accuracy >= 0.93
    everything_large = 12 * len(live)
    assert small.spent + large.spent <= 0.35 * everything_large


def test_same_words_are_asked_once(work):
    small, large = FakeModel("small", 1), FakeModel("large", 12)
    labels = work.classify_all(["Order koi?", " ORDER  KOI? ", "order koi?"], small, large, 0.0, None)
    assert len(set(labels)) == 1 and len(labels) == 3
    assert small.tries == 1 and large.tries == 0


def test_busy_model_is_asked_again(work):
    small, large = FakeModel("small", 1, busy_every=2), FakeModel("large", 12)
    waits = []
    labels = work.classify_all(["Order koi?", "Dam koto?"], small, large, 0.0, waits.append)
    assert "human" not in labels and waits == [2.0]


def test_a_model_that_stays_busy_ends_with_a_person(work):
    tries, waits = [], []

    def busy(text):
        tries.append(text)
        raise RateLimited(1.0)

    assert work.classify_all(["hello"], busy, busy, 0.5, waits.append) == ["human"]
    assert len(tries) <= 6
    assert len(waits) <= 4, "do not sleep after the last try"


def test_no_credit_stops_at_once(work):
    tries = []

    def broke(text):
        tries.append(text)
        raise OutOfCredit

    with pytest.raises(OutOfCredit):
        work.classify_all(["a", "b", "c"], broke, broke, 0.5, lambda s: None)
    assert len(tries) == 1
