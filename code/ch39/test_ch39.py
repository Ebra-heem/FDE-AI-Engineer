import json
from pathlib import Path

import pytest

import rehearse
from accuracy import between, sentence


def test_known_wilson_values():
    low, high = between(17, 20)
    assert (round(low, 3), round(high, 3)) == (0.640, 0.948)
    assert between(20, 20)[0] < 0.85  # 100% on 20 questions is not 100%


def test_more_questions_make_the_range_smaller():
    small, large = between(17, 20), between(170, 200)
    assert large[1] - large[0] < small[1] - small[0]


@pytest.mark.parametrize("right, total", [(5, 0), (6, 5), (-1, 5)])
def test_impossible_scores(right, total):
    with pytest.raises(ValueError):
        between(right, total)


def test_sentence_has_the_count_first():
    assert sentence(17, 20).startswith("17 of 20 right")


def test_our_lines_twice_and_the_room_once():
    plan = [{"say": "a", "room": ["b", "c"]}]
    rows = rehearse.rehearse(
        lambda qs: [{"answer": q, "files": []} for q in qs],
        lambda part, answer: answer != "c",
        plan,
    )
    assert [(r["kind"], r["question"], r["ok"]) for r in rows] == [
        ("say", "a", True), ("say", "a", True), ("room", "b", True), ("room", "c", False),
    ]  # fmt: skip


def test_fingerprint_sees_a_new_store(tmp_path):
    (tmp_path / "poc.py").write_text("x")
    (tmp_path / "store.json").write_text("[]")
    before = rehearse.fingerprint(tmp_path)
    (tmp_path / "store.json").write_text("[1]")
    after = rehearse.fingerprint(tmp_path)
    assert before["store"] != after["store"] and before["code"] == after["code"]


def test_every_demo_has_a_question_without_an_answer():
    plan = json.loads(Path(__file__).with_name("demo.json").read_text("utf-8"))
    assert any(part["must"] == ["NOT_IN_DOCUMENTS"] for part in plan)
