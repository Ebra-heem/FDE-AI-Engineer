"""Tests that need no model. Run: python -m pytest -q"""

import json
from types import SimpleNamespace as NS

import pytest

import audit
import grade_runs
import judge
from judge import Judge, NotJudged, Verdict


def fake_judge(monkeypatch, content):
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    j = Judge(model="fake")
    sent = {}

    def create(**kwargs):
        sent.update(kwargs)
        return NS(choices=[NS(message=NS(content=content))])

    j.client = NS(chat=NS(completions=NS(create=create)))
    return j, sent


def reply(verdict):
    fields = judge.SCHEMA["json_schema"]["schema"]["required"]
    return json.dumps({f: "x" for f in fields} | {"verdict": verdict})


def sample(human, answer="a"):
    return {"id": "x", "trap": "t", "human": human, "answer": answer}


def test_the_verdict_is_read_and_all_four_parts_are_sent(monkeypatch):
    j, sent = fake_judge(monkeypatch, reply("pass"))
    assert j("q?", "ref", "cand").passed is True
    assert sent["messages"][0]["content"] == j.rubric
    parts = json.loads(sent["messages"][1]["content"])
    assert parts == {"question": "q?", "reference": "ref", "candidate": "cand"}


@pytest.mark.parametrize("content", ["", None, "pass", '{"verdict": "maybe"}'])
def test_an_unusable_reply_is_never_a_pass_or_a_fail(monkeypatch, content):
    j, _ = fake_judge(monkeypatch, content)
    with pytest.raises(NotJudged):
        j("q", "r", "c")


def test_the_verdict_comes_last():
    assert judge.SCHEMA["json_schema"]["schema"]["required"][-1] == "verdict"


def test_false_passes_and_false_fails_are_kept_apart():
    samples = [sample(True), sample(False), sample(True)]
    result = audit.audit(samples, lambda s: Verdict(not s["human"], "r"))
    assert result["agree"] == 0
    assert len(result["false_pass"]) == 1 and len(result["false_fail"]) == 2


def test_a_judge_that_always_passes_has_kappa_zero():
    samples = [sample(True)] * 9 + [sample(False)]
    result = audit.audit(samples, lambda s: Verdict(True, "r"))
    assert result["agree"] == 9
    assert audit.kappa(samples, result) == pytest.approx(0)


def test_kappa_is_one_for_full_agreement():
    samples = [sample(True), sample(False)]
    result = audit.audit(samples, lambda s: Verdict(s["human"], "r"))
    assert audit.kappa(samples, result) == pytest.approx(1)


def test_the_cache_key_changes_with_the_rubric_and_the_reference():
    j, case = NS(model="m", rubric="a"), {"question": "q", "expected": "e"}
    first = grade_runs.key(j, case, "x")
    assert first == grade_runs.key(j, case, "x")
    assert first != grade_runs.key(NS(model="m", rubric="b"), case, "x")
    assert first != grade_runs.key(j, case | {"expected": "f"}, "x")


def test_samples_have_both_verdicts_in_every_split():
    samples = audit.read_jsonl(audit.HERE / "samples.jsonl")
    assert len({s["id"] for s in samples}) == len(samples)
    for split in {s["split"] for s in samples}:
        assert {s["human"] for s in samples if s["split"] == split} == {True, False}
