import copy
import random

import pytest

import toy_lm as t

MODEL = t.train(t.CORPUS)
UNKNOWN = "the capital of atlantis is"


def test_known_context_gives_the_seen_answer():
    assert t.generate(MODEL, "the capital of france is") == ("paris", "stop")


def test_unknown_place_still_gets_an_answer():
    assert t.generate(MODEL, UNKNOWN) == ("dhaka", "stop")


def test_low_temperature_sharpens_and_high_flattens():
    probs = t.next_token_probs(MODEL, UNKNOWN.split())
    cold, hot = (t.apply_temperature(probs, x)["dhaka"] for x in (0.5, 2.0))
    assert cold > probs["dhaka"] > hot


@pytest.mark.parametrize("temperature", [0.01, 0.5, 1, 2])
def test_probabilities_sum_to_one(temperature):
    probs = t.next_token_probs(MODEL, UNKNOWN.split())
    changed = t.apply_top_p(t.apply_temperature(probs, temperature), 0.9)
    assert sum(changed.values()) == pytest.approx(1)


def test_top_p_keeps_the_token_that_crosses_the_limit():
    probs = {"a": 0.5, "b": 0.3, "c": 0.2}
    assert list(t.apply_top_p(probs, 0.5)) == ["a"]
    assert list(t.apply_top_p(probs, 0.6)) == ["a", "b"]


@pytest.mark.parametrize("call", [
    lambda: t.apply_temperature({"a": 1.0}, 0),
    lambda: t.apply_top_p({"a": 1.0}, 0),
    lambda: t.next_token_probs({}, ["x"]),
])
def test_invalid_input_is_rejected(call):
    with pytest.raises(ValueError):
        call()


def test_cap_reports_length():
    assert t.generate(MODEL, "the capital", max_tokens=2) == ("of bangladesh", "length")


def test_same_seed_same_text_and_model_is_unchanged():
    before = copy.deepcopy(MODEL)
    a, b = (t.generate(MODEL, UNKNOWN, 1.0, rng=random.Random(3)) for _ in range(2))
    assert a == b
    assert MODEL == before
