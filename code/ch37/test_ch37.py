import json
from pathlib import Path

import pytest

from data_check import look
from extract import QUESTIONS, checked
from pick import judge

GOOD = {
    "id": "x", "name": "x", "per_week": 100, "minutes_each": 12, "target": "3 h -> 1 h",
    "data": "Jira", "access_days": 1, "simpler": None, "no_undo": False,
}  # fmt: skip
ROW = {
    "id": "1", "opened": "2026-11-01T09:00:00", "closed": "2026-11-01T11:00:00",
    "category": "vpn", "question": "q", "solution": "New certificate",
}  # fmt: skip


def test_all_three_tests_passed():
    assert judge(GOOD) == ("yes", [])


@pytest.mark.parametrize(
    "change",
    [
        {"minutes_each": 1},
        {"access_days": 77},
        {"simpler": "a form"},
        {"no_undo": True},
    ],
)
def test_one_failed_test_parks_it_with_a_reason(change):
    verdict, reasons = judge(GOOD | change)
    assert verdict == "park" and len(reasons) == 1


@pytest.mark.parametrize("key", ["per_week", "target", "access_days", "data"])
def test_unknown_is_a_question_not_a_no(key):
    assert judge(GOOD | {key: None})[0] == "ask"


def test_only_one_of_the_eight_is_ready():
    ideas = json.loads(Path(__file__).with_name("ideas.json").read_text("utf-8"))
    assert [i["id"] for i in ideas if judge(i)[0] == "yes"] == ["it-desk"]


def test_data_check_sees_the_dirt():
    late = ROW | {"id": "2", "closed": "2026-11-01T03:00:00", "solution": "Done."}
    seen = look([ROW, ROW, late, ROW | {"id": "3", "closed": ""}])
    assert seen["same_id_twice"] == 1 and seen["never_closed"] == 1
    assert seen["closed_before_opened"] == 1 and seen["real_solution"] == "75%"


def test_missing_column_is_named():
    with pytest.raises(ValueError, match="solution"):
        look([{k: v for k, v in ROW.items() if k != "solution"}])


def test_words_that_nobody_said_are_removed():
    said = dict.fromkeys(QUESTIONS) | {"per_week": "220  tickets", "target": "50%"}
    clean = checked(said, "We get 220 tickets a week")
    assert clean["per_week"] == "220 tickets" and clean["target"] == ""
