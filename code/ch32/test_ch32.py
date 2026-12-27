import json

import pytest

import assistant
from assistant import PASSAGES, REFUSAL
from model import NoAnswer
from score import SETS, HERE, VERDICTS, rows
from support import check, numbers, quoted, route, says_no

FEE = "A second visit to the same doctor within 7 days is free."


def reply(answer, support="direct", id="P-03", quote=FEE, language="English"):
    return {
        "asked": "",
        "sources": [{"id": id, "quote": quote}] if id else [],
        "language": language,
        "answer": answer,
        "support": support,
    }


def test_bangla_and_english_numbers_are_the_same():
    assert numbers("১০,০০০ টাকা, দুই ঘণ্টা") == numbers("10,000 taka, two hours")


def test_quote_must_be_word_for_word():
    text = PASSAGES["P-03"]["text"]
    assert quoted("a second visit to the same doctor", text)
    assert not quoted("a second visit to any doctor", text)
    assert not quoted("is free", text)  # two words prove nothing


def test_direct_answer_goes_out_as_it_is():
    result = route("Second visit?", reply("It is free within 7 days."), PASSAGES)
    assert (result["level"], result["text"]) == (
        "direct",
        "It is free within 7 days.",
    )


def test_the_visitors_own_numbers_make_it_inferred():
    question = "I came on the 10th. Is the 19th free?"
    result = route(question, reply("Yes, it is free."), PASSAGES)
    assert result["level"] == "inferred"
    assert FEE in result["text"] and "09600-000222" in result["text"]


def test_a_no_that_the_source_does_not_say_is_inferred():
    source = PASSAGES["P-08"]["text"]
    assert not says_no(source)
    answer = reply("No, reports are not sent home.", id="P-08", quote=source)
    level, _, notes = check("Do you send reports home?", answer, PASSAGES)
    assert (level, notes) == ("inferred", ["says no, the source does not"])


@pytest.mark.parametrize(
    "bad", [{"id": None}, {"id": "P-99"}, {"quote": "All visits are always free."}]
)
def test_no_real_source_means_no_answer(bad):
    result = route("Is it free?", reply("Yes, always free.", **bad), PASSAGES)
    assert result["level"] == "absent" and "free" not in result["text"]


def test_code_never_raises_the_level():
    assert check("Second visit?", reply("Free.", "absent"), PASSAGES)[0] == "absent"
    assert (
        check("Second visit?", reply("Free.", "inferred"), PASSAGES)[0] == "inferred"
    )


def test_refusal_is_in_the_script_of_the_question():
    result = route("ফি কত?", reply("I do not know.", "absent"), PASSAGES)
    assert result["text"].startswith("হাসপাতালের")


def test_a_broken_model_is_not_a_refusal(monkeypatch):
    def down(question):
        raise NoAnswer("timeout")

    monkeypatch.setattr(assistant, "draft", down)
    assert assistant.answer("Is it free?")["level"] == "down"


def test_the_prompt_holds_the_sentence_we_count():
    assert REFUSAL in assistant.EXIT


def test_every_saved_reply_has_a_question_and_a_verdict():
    for name, file in SETS.items():
        questions = rows(HERE / file)
        ids = {q["id"] for q in questions}
        assert all(p in PASSAGES for q in questions for p in q["passages"])
        for row in rows(HERE / "results" / f"{name}.jsonl"):
            assert row["id"] in ids and row["id"] in VERDICTS[row["version"]]
            assert row["reply"], json.dumps(row)
