"""Tests that need no model. Run: python -m pytest -q"""

import json
from types import SimpleNamespace as NS

import pytest

import faithful
import scorecard
from search_score import cases, hit, mean, recall, reciprocal_rank


def test_hit_needs_one_right_passage_and_recall_counts_all():
    needs, got = ["A", "B"], ["x", "B", "y", "z", "A"]
    assert hit(needs, got, 4) and recall(needs, got, 4) == 0.5
    assert not hit(needs, got, 1) and recall(needs, got, 5) == 1


def test_reciprocal_rank_uses_the_first_right_passage():
    assert reciprocal_rank(["A"], ["A", "x"]) == 1
    assert reciprocal_rank(["A"], ["x", "x", "A"]) == pytest.approx(1 / 3)
    assert reciprocal_rank(["A"], ["x"]) == 0


def test_the_example_in_the_notes():
    pairs = [
        ("p-14", ["p-02", "p-14", "p-31", "p-08"]),
        ("p-27", ["p-05", "p-11", "p-19", "p-40"]),
    ]
    assert mean(hit([want], got, 4) for want, got in pairs) == 0.5


def test_silent_questions_are_left_out_of_the_search_score():
    assert all(c["needs"] for c in cases())


@pytest.mark.parametrize(
    "needs, hits, correct, faithful_, expected",
    [
        (["A"], ["A"], True, True, "good"),
        (["A"], ["x"], False, True, "not fetched"),
        (["A"], ["x"], False, False, "not fetched"),
        (["A"], ["A"], False, True, "incomplete"),
        (["A"], ["A"], False, False, "unsupported"),
        (["A"], ["A"], True, False, "unsupported"),
        ([], ["x"], False, False, "guessed"),
        ([], ["x"], False, True, "incomplete"),
        ([], ["x"], True, True, "good"),
    ],
)
def test_the_earliest_wrong_step_is_the_cause(
    needs, hits, correct, faithful_, expected
):
    assert scorecard.cause(needs, hits, correct, faithful_) == expected


def statement(**changes):
    base = {"text": "t", "kind": "rule", "source": "[H-01]", "check": "c"}
    return base | {"supported": True} | changes


def test_a_source_that_was_never_sent_is_not_a_source():
    assert faithful.unsupported([statement()], ["H-01"]) == []
    assert faithful.unsupported([statement(source="H-09")], ["H-01"])
    assert faithful.unsupported([statement(source="none")], ["H-01"])
    assert faithful.unsupported([statement(kind="gap", source="none")], []) == []
    assert faithful.unsupported([statement(supported=False)], ["H-01"])


@pytest.mark.parametrize("content", [None, "", "yes", "{}"])
def test_no_verdict_is_never_counted_as_faithful(content):
    reply = NS(choices=[NS(message=NS(content=content))])
    client = NS(chat=NS(completions=NS(create=lambda **kwargs: reply)))
    with pytest.raises(faithful.NotJudged):
        faithful.judge(client, "m", "q", "a", ["H-01"], {"H-01": "text"})


def test_people_have_read_every_answer():
    people = scorecard.read_jsonl(scorecard.HERE / "people.jsonl")
    for name in ("hybrid", "rerank"):
        rows = scorecard.read_jsonl(scorecard.HERE / f"answers-{name}.jsonl")
        assert {r["id"] for r in rows} == {
            p["id"] for p in people if p["run"] == name
        }


def test_the_report_shows_the_bar_and_every_failure():
    bar = json.loads((scorecard.HERE / "bar.json").read_text(encoding="utf-8"))
    text = scorecard.report(scorecard.score("hybrid"), scorecard.score("rerank"), bar)
    assert "18 of 22" in text and "22 of 22" in text and "not measured yet" in text
    assert text.count("- **G-") == 29 - scorecard.score("rerank")["causes"]["good"]
