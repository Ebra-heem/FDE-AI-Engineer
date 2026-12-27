"""Tests that need no model. Run: python -m pytest -q"""

import json

import pytest

import evaluate
import gate

EXAM = {"model": "m", "runs": 5, "notices": "n", "cases": "c", "rule": "r"}


def sheet(prompt="p", **passes):
    """sheet(A=5, B=2): A passed 5 of 5 runs, B passed 2 of 5."""
    passed = {k: [True] * n + [False] * (5 - n) for k, n in passes.items()}
    return {"prompt": prompt, "exam": dict(EXAM), "passed": passed}


def rule(minimum=1, never_fail=()):
    return {"minimum": minimum, "never_fail": list(never_fail)}


def run_gate(tmp_path, monkeypatch, old, new, limits):
    for name, data in {"old": old, "new": new, "rule": limits}.items():
        (tmp_path / f"{name}.json").write_text(json.dumps(data))
    monkeypatch.setenv("GATE_RULE", str(tmp_path / "rule.json"))
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    return gate.main([str(tmp_path / "old.json"), str(tmp_path / "new.json")])


def test_an_equal_total_does_not_hide_a_broken_question(tmp_path, monkeypatch):
    old, new = sheet(A=5, B=5, C=0), sheet(A=5, B=0, C=5)
    assert len(gate.solid(old)) == len(gate.solid(new)) == 2
    assert run_gate(tmp_path, monkeypatch, old, new, rule(2)) == 1
    assert gate.compare(old, new) == {"broken": ["B"], "shaky": [], "fixed": ["C"]}


def test_one_lost_run_is_reported_but_does_not_block(tmp_path, monkeypatch, capsys):
    old, new = sheet(A=5, B=5), sheet(A=5, B=4)
    assert run_gate(tmp_path, monkeypatch, old, new, rule(1)) == 0
    assert "| shaky | B | 5 of 5 | 4 of 5 |" in capsys.readouterr().out


def test_a_question_that_must_never_fail_blocks_on_one_lost_run():
    reasons = gate.reasons_to_block(sheet(A=5), sheet(A=4), rule(0, ["A"]))
    assert reasons == ["must never fail: A"]


def test_below_the_minimum_blocks():
    assert gate.reasons_to_block(sheet(A=0), sheet(A=0), rule(1))


@pytest.mark.parametrize("part", EXAM)
def test_different_exams_are_never_compared(tmp_path, monkeypatch, part):
    new = sheet(A=5)
    new["exam"][part] = "other"
    assert run_gate(tmp_path, monkeypatch, sheet(A=5), new, rule()) == 2


def test_a_missing_or_damaged_sheet_does_not_open_the_gate(tmp_path):
    assert gate.main([str(tmp_path / "none.json"), "x"]) == 2
    (tmp_path / "bad.json").write_text("{")
    assert gate.main([str(tmp_path / "bad.json"), str(tmp_path / "bad.json")]) == 2
    assert gate.main([]) == 2


def test_only_the_measured_prompt_can_be_released(tmp_path):
    prompt = tmp_path / "live.txt"
    prompt.write_text("be kind", encoding="utf-8")
    digest = gate.hashlib.sha256(b"be kind").hexdigest()
    (tmp_path / "base.json").write_text(json.dumps({"prompt": digest}))
    assert gate.release(str(tmp_path / "base.json"), str(prompt)) == 0
    prompt.write_text("be kind.", encoding="utf-8")
    assert gate.release(str(tmp_path / "base.json"), str(prompt)) == 1


def test_a_second_run_asks_only_what_changed(tmp_path):
    cases, asked = [{"id": "A", "question": "a"}, {"id": "B", "question": "b"}], []

    def ask(question):
        asked.append(question)
        return "answer"

    file = tmp_path / "a.jsonl"
    evaluate.ask_all(cases, "prompt", "m", 2, file, ask)
    assert asked == ["a", "b", "a", "b"]
    evaluate.ask_all(cases, "prompt", "m", 2, file, ask)
    assert len(asked) == 4
    evaluate.ask_all(cases, "new prompt", "m", 1, file, ask)
    assert len(asked) == 6


def test_a_crash_keeps_the_answers_so_far(tmp_path):
    cases = [{"id": "A", "question": "a"}, {"id": "B", "question": "b"}]

    def ask(question):
        if question == "b":
            raise evaluate.LLMError("server", "down")
        return "answer"

    file = tmp_path / "a.jsonl"
    with pytest.raises(evaluate.LLMError):
        evaluate.ask_all(cases, "prompt", "m", 1, file, ask)
    assert len(evaluate.read_jsonl(file)) == 1
