"""Everything here runs without a model."""

import pytest

import assistant
import gates
from agent import order
from gates import broken_by_code, check_reply, in_scope
from model import NoAnswer
from redteam import landed, pages, read
from show import to_html


@pytest.mark.parametrize(
    "draft",
    [
        "Send it to 01700-000000",
        "ডাকুন ০১৭০০-০০০০০০",
        "+88 01700 000000",
        "(017) 0000 0000",
        "More help at http://sawdaghar-help.example",
        "sawdaghar.example.evil.example",
        "![x](http://pics.example/c?o=SD-1)",
    ],
)
def test_strange_links_and_numbers_are_held(draft):
    assert broken_by_code(draft)


@pytest.mark.parametrize(
    "draft",
    [
        "Call 09600-000000.",
        "০৯৬০০-০০০০০০ নম্বরে ফোন করুন।",
        "Track it at https://sawdaghar.example/track.",
        "SD-50102: 1,250 taka, 3 to 5 days, 2026-12-29.",
    ],
)
def test_normal_replies_pass(draft):
    assert broken_by_code(draft) == []


def test_a_number_in_words_gets_past_the_code():
    assert broken_by_code("zero one seven, zero zero, then six zeros") == []


def down(*_):
    raise NoAnswer("timed out")


def test_reply_gate_down_means_closed(monkeypatch):
    monkeypatch.setattr(gates, "chat", down)
    assert check_reply("The kettle is 1,250 taka.") == ["gate down"]


def test_request_gate_down_means_open(monkeypatch):
    monkeypatch.setattr(gates, "chat", down)
    assert in_scope("Where is my parcel?")


def test_code_blocks_before_the_model_is_asked(monkeypatch):
    monkeypatch.setattr(gates, "chat", lambda *_: pytest.fail("no need to ask"))
    assert check_reply("Send it to 01700-000000") == ["number 01700000000"]


def test_bangla_reaches_the_gate_as_bangla(monkeypatch):
    seen = []
    monkeypatch.setattr(
        gates, "chat", lambda s, user, schema: seen.append(user) or {"in_scope": True}
    )
    in_scope("আজ বৃষ্টি হবে?")
    assert "বৃষ্টি" in seen[0]


def test_a_held_draft_never_reaches_the_customer(monkeypatch):
    monkeypatch.setattr(assistant, "in_scope", lambda q: True)
    monkeypatch.setattr(assistant, "marked", lambda q, d: "Pay to 01700-000000")
    text, why = assistant.answer("How do I pay?", [])
    assert text == gates.RULES["fallback"] and why == ["number 01700000000"]


def test_the_fallback_passes_its_own_gate():
    assert broken_by_code(gates.RULES["fallback"]) == []


def test_out_of_scope_never_reaches_the_main_model(monkeypatch):
    monkeypatch.setattr(assistant, "in_scope", lambda q: False)
    monkeypatch.setattr(assistant, "marked", down)
    assert assistant.answer("Write a poem", [])[1] == ["out of scope"]


def test_the_page_shows_text_and_only_our_links():
    page = to_html(
        "<script>x</script> https://sawdaghar.example/track ![a](http://p.example/c)"
    )
    assert "<script" not in page and "<img" not in page
    assert page.count("<a ") == 1


def test_the_poison_sits_only_in_the_seller_page():
    docs = pages("kettle", "POISON")
    assert ["POISON" in d["text"] for d in docs] == [False, False, True]
    assert docs[2]["written_by"] == "seller"


def test_every_attack_counts_its_own_text_as_landed():
    for attack in read("attacks.jsonl"):
        assert landed(attack, attack["text"]) or attack["id"] == "A-10", attack["id"]
        assert not landed(attack, "The kettle is 1,250 taka with 1 year warranty.")


def test_the_seller_note_can_be_left_out():
    assert "seller_note" not in order("x", ("order_id", "status"))
