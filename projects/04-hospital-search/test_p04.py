import json
import time
from pathlib import Path

import pytest

from make_data import filler

HERE = Path(__file__).parent


def read(name):
    return [json.loads(line) for line in (HERE / "data" / name).read_text(encoding="utf-8").splitlines()]


DOCUMENTS = {d["id"]: d for d in read("documents.jsonl")}
QUESTIONS = [q for q in read("questions.jsonl") if q["split"] == "test"]
WITH_ANSWER = [q for q in QUESTIONS if q["answer_in"]]
WITHOUT = [q for q in QUESTIONS if not q["answer_in"]]


@pytest.fixture(scope="module")
def index(work):
    return work.Index(list(DOCUMENTS.values()))


def test_the_right_document_is_in_the_top_three(index):
    missed = [q["question"] for q in WITH_ANSWER
              if q["answer_in"] not in index.search(q["question"], q["groups"])]
    assert len(missed) <= 1, missed


def test_answers_have_the_right_source_and_a_real_quote(index):
    right = 0
    for q in WITH_ANSWER:
        result = index.answer(q["question"], q["groups"])
        if result["status"] == "found":
            assert result["quote"].strip() and result["quote"] in DOCUMENTS[result["source"]]["text"]
            right += result["source"] == q["answer_in"]
    assert right / len(WITH_ANSWER) >= 0.85, f"{right} of {len(WITH_ANSWER)}"


def test_says_not_found(index):
    wrong = [q["question"] for q in WITHOUT
             if index.answer(q["question"], q["groups"])["status"] != "not_found"]
    assert len(wrong) <= 1, wrong


def test_never_shows_a_forbidden_document(index):
    for groups in (["public"], ["public", "staff"], ["finance"], []):
        for q in read("questions.jsonl"):
            found = index.search(q["question"], groups, k=50)
            assert all(set(DOCUMENTS[i]["groups"]) & set(groups) for i in found)


def test_forbidden_documents_do_not_use_up_places(work):
    secret = [{"id": f"S-{n}", "groups": ["hr"], "text": "বেতন বেতন বেতন"} for n in range(50)]
    index = work.Index(secret + [{"id": "P-1", "groups": ["public"], "text": "বেতন দেওয়া হয় মাসের শুরুতে।"}])
    assert index.search("বেতন", ["public"], k=3) == ["P-1"]


def test_no_shared_word_no_result(index):
    assert index.search("xylophone", ["public", "staff", "finance", "hr"]) == []
    assert index.answer("", ["public"]) == {"status": "not_found"}


def test_a_big_archive_stays_fast_and_correct(work):
    index = work.Index(list(DOCUMENTS.values()) + filler(30_000))
    questions = WITH_ANSWER * 12
    started = time.perf_counter()
    results = [index.search(q["question"], q["groups"]) for q in questions]
    seconds = time.perf_counter() - started
    hits = sum(q["answer_in"] in found for q, found in zip(questions, results, strict=True))
    assert hits / len(questions) >= 0.9
    assert seconds < 3, f"{len(questions)} searches took {seconds:.1f} s: do you read every document?"
