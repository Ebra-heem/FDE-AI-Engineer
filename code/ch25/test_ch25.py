import json
import shutil

import pytest

import agreement
import grading
import report
from agreement import AgreementBroken, check, seal

WRITTEN = json.loads((agreement.HERE / "rule.json").read_text(encoding="utf-8"))
RULE = WRITTEN["phrases"]


def lacks(answer, *must):
    return grading.missing(answer, [list(m) for m in must], RULE)


def test_bangla_and_latin_digits_are_the_same():
    assert lacks("ফি ৫০০ টাকা।", ["500"]) == []
    assert lacks("The fee is 1,500 taka.", ["=1500"]) == []


def test_whole_word_does_not_match_inside_another():
    assert lacks("নাম লিখুন", ["=না"]) == ["=না"]
    assert lacks("খোলা থাকে না।", ["=না"]) == []
    assert lacks("See the notice.", ["=no"]) == ["=no"]


def test_silent_question_needs_both_parts():
    must = ["@not_covered"], ["@office"]
    assert lacks("নোটিশে নেই। রেজিস্ট্রার অফিসে জানুন।", *must) == []
    assert lacks("আমার জানা নেই।", *must) == ["@office"]
    assert lacks("রেজিস্ট্রার অফিসে জানুন।", *must) == ["@not_covered"]


@pytest.mark.parametrize(
    "good, total, low, high", [(5, 5, 57, 100), (37, 45, 69, 91), (0, 5, 0, 43)]
)
def test_interval(good, total, low, high):
    assert [round(100 * x) for x in grading.interval(good, total)] == [low, high]


@pytest.fixture
def folder(tmp_path):
    for name in agreement.SEALED:
        shutil.copy(agreement.HERE / name, tmp_path)
    return tmp_path


def test_a_quiet_edit_breaks_the_seal(folder):
    with pytest.raises(AgreementBroken, match="nothing is agreed"):
        check(folder)
    seal("both sides", folder)
    assert check(folder)["version"] == 1
    mark = folder / "pass_mark.json"
    mark.write_text(mark.read_text().replace("0.85", "0.70"))
    with pytest.raises(AgreementBroken, match="pass_mark.json"):
        check(folder)
    assert seal("both sides, after the meeting", folder)["version"] == 2
    assert check(folder)["version"] == 2


def write_runs(folder, answer, error=None, skip_last=False):
    rows, stamp = [], check(folder)["files"]["questions.jsonl"][:12]
    for q in report.read_jsonl(folder / "questions.jsonl"):
        for run in range(1, 6):
            text = answer(q, run)
            row = {"id": q["id"], "run": run, "questions": stamp, "answer": text}
            rows.append(row | {"error": error})
    rows = rows[:-1] if skip_last else rows
    (folder / "runs").mkdir(exist_ok=True)
    lines = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    (folder / "runs" / "x.jsonl").write_text(lines, encoding="utf-8")


def perfect(q, run=1):
    phrases = [RULE.get(group[0], group)[0] for group in WRITTEN["must"][q["id"]]]
    return " ".join(p.lstrip("=") for p in phrases)


@pytest.fixture
def sealed(folder, monkeypatch):
    seal("both sides", folder)
    monkeypatch.setattr(report, "HERE", folder)
    monkeypatch.setattr(report, "check", lambda: check(folder))
    return folder


def test_one_bad_run_of_a_silent_question_fails_everything(sealed, capsys):
    write_runs(sealed, perfect)
    assert report.main("x") == 0
    write_runs(sealed, lambda q, r: "" if (q["id"], r) == ("C-01", 3) else perfect(q))
    assert report.main("x") == 1
    assert "C-01 failed 1 of 5 runs" in capsys.readouterr().out


def test_failed_calls_are_not_a_score(sealed):
    write_runs(sealed, perfect, error="timeout")
    with pytest.raises(report.NotMeasured, match="timeout"):
        report.main("x")
    write_runs(sealed, perfect, skip_last=True)
    with pytest.raises(report.NotMeasured, match="not every question"):
        report.main("x")


def test_answers_to_other_questions_are_not_compared(sealed):
    write_runs(sealed, perfect)
    file = sealed / "questions.jsonl"
    file.write_text(file.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    seal("both sides, new questions", sealed)
    with pytest.raises(report.NotMeasured, match="another set"):
        report.main("x")


def test_a_better_checker_can_grade_old_answers(sealed):
    write_runs(sealed, perfect)
    file = sealed / "rule.json"
    file.write_text(file.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    seal("both sides, checker corrected", sealed)
    assert report.main("x") == 0


def test_every_question_has_a_rule():
    ids = [q["id"] for q in report.read_jsonl(agreement.HERE / "questions.jsonl")]
    assert sorted(ids) == sorted(WRITTEN["must"]) and len(set(ids)) == len(ids)
