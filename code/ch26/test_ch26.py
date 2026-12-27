import csv
import json

import pytest

import golden
from clean import HERE, by_pattern, clean, read_jsonl

TEXTS = golden.notices()


@pytest.fixture
def cases():
    return read_jsonl(golden.FILE)


def get(cases, cid):
    return next(c for c in cases if c["id"] == cid)


def kinds(text):
    return [kind for kind, _ in by_pattern(text)]


def test_patterns_read_bangla_digits_and_spaces():
    assert kinds("ফোন ০১৮০০০০০০০৩") == ["phone"]
    assert kinds("call +880 1900 000002 now") == ["phone"]
    assert kinds("2021-1-60-045") == ["student_id"]
    assert kinds("trx 9HK4TT21") == ["trx_id"]


def test_patterns_leave_amounts_and_courses_alone():
    assert by_pattern("CSE 303 fee 1200 taka, cgpa 3.45, 148 credits, 2026") == []


def test_clean_replaces_the_longest_piece_first():
    hits = [("person", "Karim"), ("person", "Karim Uddin")]
    assert clean("I am Karim Uddin", hits) == "I am [person]"


def test_the_book_set_is_ready(cases):
    assert golden.problems(cases, TEXTS) == []
    assert len(cases) >= 25


def test_a_changed_answer_loses_its_signature(cases):
    get(cases, "G-19")["expected"] = "৩০০ টাকা"
    assert golden.problems(cases, TEXTS) == [
        "G-19: changed after Registrar's office signed it"
    ]


def test_a_changed_notice_makes_the_signature_stale(cases):
    texts = TEXTS | {"H-08": TEXTS["H-08"].replace("২০০", "৩০০")}
    found = golden.problems(cases, texts)
    assert found == ["G-19: changed after Registrar's office signed it"]


def test_personal_data_and_wrong_kind_are_reported(cases):
    get(cases, "G-02")["question"] += " 01700-000001"
    get(cases, "G-21")["notices"] = ["H-08"]
    found = " ".join(golden.problems(cases, TEXTS))
    assert "G-02: personal data left: ['phone']" in found
    assert "G-21: silent cases name no notice" in found


def test_one_fact_cannot_sit_on_both_sides(cases):
    tuned = next(c for c in cases if c["split"] == "tune" and c["notices"])
    final = next(c for c in cases if c["split"] == "final" and c["notices"])
    final["notices"] = tuned["notices"]
    assert any("in tune and in final" in p for p in golden.problems(cases, TEXTS))


def test_split_never_moves_old_cases(cases):
    before = {c["id"]: c["split"] for c in cases}
    twin = get(cases, "G-01") | {"id": "G-99", "split": None}
    cases.append(twin)
    golden.split(cases, seed=1)
    assert {c["id"]: c["split"] for c in cases[:-1]} == before
    assert twin["split"] == before["G-01"]


def test_a_failure_is_an_unsigned_draft_in_tune(cases):
    old = get(cases, "G-01")
    assert old["split"] == "final"
    number = len(cases) + 1
    new = golden.add(cases, "bl", "hard", ["H-01"], "65% attendance, exam dite dibe?")
    assert (new["id"], new["split"], old["split"]) == (f"G-{number}", "tune", "tune")
    assert golden.problems(cases, TEXTS) == [
        f"G-{number}: no expected answer or no must",
        f"G-{number}: not signed",
    ]


def test_the_sheet_and_the_signature(cases, tmp_path):
    for cid in ("G-01", "G-02", "G-03"):
        get(cases, cid)["approval"] = None
    path = tmp_path / "review.csv"
    assert golden.write_sheet(cases, TEXTS, path) == 3
    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    for row, ok in zip(rows, ("yes", "no", "Yes")):
        row["ok"] = ok
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        out = csv.DictWriter(file, rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    get(cases, "G-03")["question"] += "?"  # edited while the sheet was away
    notes = golden.sign(cases, TEXTS, path, "Registrar's office")
    assert [n.split(":")[0] for n in notes] == ["G-02", "G-03"]
    assert golden.approved(get(cases, "G-01"), TEXTS)


def test_no_private_text_is_left_in_the_set():
    truth = json.loads((HERE / "pii_truth.json").read_text(encoding="utf-8"))
    text = (HERE / "golden.jsonl").read_text(encoding="utf-8")
    assert [p for pieces in truth.values() for p in pieces if p in text] == []
