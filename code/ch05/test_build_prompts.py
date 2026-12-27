import json

import pytest

import build_prompts as b

GOOD = {"id": "N-1", "title": "ফি", "body": "ফি ১,৫০০ টাকা।", "audience": "applicants"}


def test_prompt_contains_the_facts_unchanged():
    prompt = b.make_prompt(GOOD)
    assert "ফি ১,৫০০ টাকা।" in prompt
    assert "for applicants." in prompt


def test_braces_in_a_notice_are_plain_text():
    assert "{audience}" in b.make_prompt(GOOD | {"body": "Use {audience} here"})


@pytest.mark.parametrize("notice, expected", [
    ("text", "not a JSON object"),
    ({k: v for k, v in GOOD.items() if k != "audience"}, "missing or empty: audience"),
    (GOOD | {"body": "  "}, "missing or empty: body"),
    (GOOD | {"id": 7}, "missing or empty: id"),
])
def test_problems_are_named(notice, expected):
    assert b.find_problem(notice) == expected


def test_one_bad_notice_does_not_stop_the_rest():
    records, skipped = b.convert([GOOD, "bad", GOOD | {"id": "N-2"}, GOOD])
    assert [r["id"] for r in records] == ["N-1", "N-2"]
    assert skipped == ["item 2: not a JSON object", "item 4: duplicate id: N-1"]


def test_bangla_survives_the_round_trip(tmp_path):
    source, target = tmp_path / "in.json", tmp_path / "out.jsonl"
    source.write_text(json.dumps([GOOD]), encoding="utf-8-sig")
    assert b.main(["x", str(source), str(target)]) == 0
    text = target.read_text(encoding="utf-8")
    assert "১,৫০০" in text
    assert json.loads(text)["prompt"] == b.make_prompt(GOOD)
    assert list(tmp_path.glob("*.tmp")) == []


@pytest.mark.parametrize("content", ["{", "{}", "[]"])
def test_unusable_file_keeps_the_old_output(tmp_path, content):
    source, target = tmp_path / "in.json", tmp_path / "out.jsonl"
    source.write_text(content, encoding="utf-8")
    target.write_text("old", encoding="utf-8")
    assert b.main(["x", str(source), str(target)]) == 2
    assert target.read_text(encoding="utf-8") == "old"


def test_input_is_never_overwritten(tmp_path):
    source = tmp_path / "in.json"
    source.write_text(json.dumps([GOOD]), encoding="utf-8")
    assert b.main(["x", str(source), str(source)]) == 2
    assert json.loads(source.read_text(encoding="utf-8")) == [GOOD]
