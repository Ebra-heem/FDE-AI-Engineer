"""Tests that need no download. Run: python -m pytest -q"""

import json
from pathlib import Path

import pytest
import torch
from torch import nn

from decide import next_step
from experiment import grade_fact, grade_ticket, read, with_list
from lora import LoRA, add_lora
from make_data import FEES, NEVER_TRAINED, REFUSED

HERE = Path(__file__).resolve().parent


def test_a_new_lora_layer_changes_nothing():
    base, x = nn.Linear(6, 4), torch.randn(3, 6)
    assert torch.equal(LoRA(base, rank=2)(x), base(x))


def test_only_the_new_weights_are_trained():
    model = nn.ModuleDict({"q_proj": nn.Linear(100, 100), "other": nn.Linear(9, 9)})
    frozen = model["q_proj"].weight.clone()
    weights = add_lora(model, rank=2)
    assert sum(w.numel() for w in weights) == 2 * (100 + 100)
    step = torch.optim.SGD(weights, lr=1.0)
    model["q_proj"](torch.ones(1, 100)).sum().backward()
    step.step()
    assert torch.equal(model["q_proj"].base.weight, frozen)


def test_a_price_nobody_taught_counts_as_invented():
    known, unknown = {"known": True, "answer": "650 taka."}, {"known": False}
    assert grade_fact(known, "It is 650 taka.") == "right"
    assert grade_fact(known, "650 or 850 taka") == "wrong"
    assert grade_fact(known, "I do not know.") == "wrong"
    assert grade_fact(unknown, "1,350 taka.") == "invented"
    assert grade_fact(unknown, "I do not know.") == "no number"
    assert grade_ticket({"answer": "D1"}, "D1.") == "wrong"


def test_test_questions_never_appear_in_training():
    for name in ("facts", "refusals", "tickets"):
        train = {r["ask"] for r in read(f"{name}_train.jsonl")}
        assert not train & {r["ask"] for r in read(f"{name}_test.jsonl")}
    assert not set(FEES) & set(NEVER_TRAINED + REFUSED)
    assert not set(NEVER_TRAINED) & set(REFUSED)


def test_the_new_list_has_only_new_prices():
    assert "Chess: 350" in with_list() and "Chess: 850" in with_list(500)


SHEETS = {
    "1-university-rules": "RAG",
    "2-dates-and-days": "CODE",
    "3-courier-codes": "FINE-TUNE",
    "4-newspaper-voice": "PROMPT",
}


@pytest.mark.parametrize("name", SHEETS)
def test_the_four_sheets(name):
    sheet = json.loads((HERE / "sheets" / f"{name}.json").read_text(encoding="utf-8"))
    assert next_step(sheet)[0] == SHEETS[name]


@pytest.mark.parametrize(
    "change, expected",
    [
        ({"golden_set": False}, "EVALS"),
        ({"best_score": 96}, "STOP"),
        ({"bigger_model_tried": False}, "BIGGER MODEL"),
        ({"reason_to_own": ""}, "STOP"),
        ({"checked_examples": 10}, "COLLECT"),
        ({"rights_in_writing": False}, "ASK"),
        ({"owner": ""}, "ASK"),
    ],
)
def test_one_open_point_is_enough_to_wait(change, expected):
    file = HERE / "sheets" / "3-courier-codes.json"
    sheet = json.loads(file.read_text(encoding="utf-8"))
    assert next_step(sheet | change)[0] == expected
