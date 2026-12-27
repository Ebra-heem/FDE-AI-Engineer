import json

import pytest

from grounding import check, grounded_answer, holds_quote
from llm_client import LLMError, Reply
from page import mark_quote, render
from store import Hit

FEE = Hit("H-08", 0.5, "নির্ধারিত তারিখের পরে ফি দিলে প্রতি সপ্তাহে ২০০ টাকা জরিমানা যোগ হবে।")
MARKS = Hit("H-04", 0.4, "Apply for re-checking within ten days. The fee is 500 taka.")
HITS = [FEE, MARKS]
GOOD = {"id": "H-08", "quote": "প্রতি সপ্তাহে ২০০ টাকা জরিমানা"}


def reply(answer, *citations):
    return json.dumps({"answer": answer, "citations": citations}, ensure_ascii=False)


def test_good_answer_passes():
    result = check(reply("The fine is 200 taka a week.", GOOD), "late fee?", HITS)
    assert (result.status, [c.id for c in result.citations]) == ("answered", ["H-08"])


def test_invented_id_is_dropped_but_the_good_one_stays():
    result = check(reply("200 taka a week.", GOOD, {"id": "H-99", "quote": "a b c"}), "?", HITS)
    assert result.status == "answered" and len(result.citations) == 1
    assert result.problems == ["H-99: we never sent this id"]


@pytest.mark.parametrize("text, problem", [
    (reply("200 taka a week."), "no citation"),
    (reply("200 taka.", {"id": "sla-9", "quote": "x y z"}), "never sent"),
    (reply("200 taka.", {"id": "H-08", "quote": "fine is 200 taka"}), "quote is not in"),
    (reply("200 taka.", {"id": "H-04", "quote": GOOD["quote"]}), "quote is not in"),  # wrong id
    (reply("The fine is 500 taka.", GOOD), "numbers not in the cited"),  # 500 is in H-04 only
    (reply("NOT_IN_DOCUMENTS but 200", GOOD), "refuses"),
    ("The fine is 200 taka a week.", "not the JSON"),
    ('{"answer": "x"}', "not the JSON"),
])
def test_unsupported_answers_are_not_shown(text, problem):
    result = check(text, "late fee?", HITS)
    assert (result.status, result.answer) == ("unsupported", "")
    assert problem in "; ".join(result.problems)


def test_refusal_is_a_normal_result():
    assert check(reply("NOT_IN_DOCUMENTS"), "pool?", HITS).status == "not_found"
    fenced = "```json\n" + reply("NOT_IN_DOCUMENTS") + "\n```"
    assert check(fenced, "pool?", HITS).status == "not_found"


def test_quote_ignores_case_marks_and_digit_script_but_not_words():
    assert holds_quote("within TEN days, the fee", MARKS.body)
    assert holds_quote("প্রতি সপ্তাহে 200 টাকা", FEE.body)
    assert not holds_quote("within ten working days", MARKS.body)
    assert not holds_quote("The fee", MARKS.body)  # too short to prove anything


def test_a_true_quote_can_still_carry_a_wrong_answer():
    # the known limit: code compares words, it does not understand them
    text = reply("You can pay late without any problem.", GOOD)
    assert check(text, "late fee?", HITS).status == "answered"


class FakeClient:
    def __init__(self, text):
        self.text = text

    def ask(self, question, system=None):
        if isinstance(self.text, Exception):
            raise self.text
        return Reply(self.text, "stop", "fake", 1, 1, 0, None, 0.0)


def test_no_hits_and_no_model():
    assert grounded_answer(FakeClient(""), "q", []).status == "not_found"
    assert grounded_answer(FakeClient(LLMError("server", "x")), "q", HITS).status == "failed"


def test_page_marks_the_quote_and_escapes_everything():
    evil = Hit("X-1", 0.9, "Pay <b>before</b> the first class & keep the receipt.")
    result = check(reply("Pay <i>early</i>.", {"id": "X-1", "quote": "the first class & keep"}),
                   "<script>", [evil])
    html = render("<script>", result, [evil, FEE])
    assert "<mark>the first class &amp; keep</mark>" in html
    assert "<script>" not in html and "<b>" not in html and "<i>" not in html
    assert "H-08" not in html  # only cited passages are shown beside an answer


def test_mark_finds_the_words_in_either_digit_script():
    marked = "নির্ধারিত তারিখের পরে ফি দিলে <mark>প্রতি সপ্তাহে ২০০ টাকা</mark> জরিমানা যোগ হবে।"
    assert mark_quote(FEE.body, "প্রতি সপ্তাহে ২০০ টাকা") == marked
    assert mark_quote(FEE.body, "প্রতি সপ্তাহে 200 টাকা") == marked
    assert "<mark>" not in mark_quote(FEE.body, "not in the passage")
