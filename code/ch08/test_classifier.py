import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "ch06"))
import classifier as c
from llm_client import Reply

GOOD = "category=delivery; urgent=no; order_id=none"


class FakeClient:
    def __init__(self, *texts):
        self.texts, self.calls = list(texts), []

    def chat(self, messages):
        self.calls.append(list(messages))
        text = self.texts.pop(0)
        return Reply(text, "stop" if text else "length", "fake", 1, 1, 0, None, 0.1)


def test_good_line_is_parsed():
    label = c.parse("category=payment; urgent=yes; order_id=SD-10233", "SD-10233 টাকা")
    assert label == c.Label("payment", True, "SD-10233")


@pytest.mark.parametrize("reply", [
    "Sure! " + GOOD,
    GOOD + "\nThank you",
    GOOD.replace("delivery", "late"),
    GOOD.replace("no;", "maybe;"),
    GOOD.replace("none", "SD-99999"),
    GOOD.replace("none", "SD-১০২৩৩"),
    "",
])
def test_unusable_lines_are_rejected(reply):
    with pytest.raises(c.BadReply):
        c.parse(reply, "Where is it?")


def test_one_repair_is_tried_with_the_reason():
    client = FakeClient("Sure! " + GOOD, GOOD)
    assert c.classify(client, "kobe pabo?").category == "delivery"
    assert "does not match the layout" in client.calls[1][-1]["content"]


def test_two_bad_replies_go_to_a_person():
    client = FakeClient("bad", "still bad")
    assert c.classify(client, "hi") is None
    assert len(client.calls) == 2


@pytest.mark.parametrize("message", ["", "   ", "x" * 2001])
def test_empty_or_huge_messages_cost_nothing(message):
    client = FakeClient()
    assert c.classify(client, message) is None
    assert client.calls == []


def test_cut_reply_goes_to_a_person():
    assert c.classify(FakeClient(""), "hi") is None


def test_every_example_in_the_prompt_passes_the_parser():
    lines = c.PROMPT.read_text(encoding="utf-8").splitlines()
    pairs = [(line, lines[i + 1]) for i, line in enumerate(lines)
             if line.startswith("Message: ")]
    assert len(pairs) == 3
    for message, reply in pairs:
        c.parse(reply, message)


def test_test_set_does_not_reuse_prompt_examples():
    prompt = c.PROMPT.read_text(encoding="utf-8")
    for line in (HERE / "test_set.jsonl").read_text(encoding="utf-8").splitlines():
        message = json.loads(line)["message"]
        assert not message or message not in prompt
