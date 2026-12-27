import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "ch06"))
import prompt_store as store
import replay
from llm_client import LLMError, Reply


@pytest.fixture
def folder(tmp_path):
    (tmp_path / "hello.txt").write_text("Say hello.\n", encoding="utf-8")
    store.release("hello", "model-a", "Owner", "first", tmp_path)
    return tmp_path


def test_released_prompt_loads(folder):
    prompt = store.load("hello", folder)
    assert (prompt.text, prompt.model) == ("Say hello.\n", "model-a")
    assert len(prompt.version) == 12


def test_edited_prompt_is_refused_until_released(folder):
    (folder / "hello.txt").write_text("Say goodbye.\n", encoding="utf-8")
    with pytest.raises(store.NotReleased, match="changed after approval"):
        store.load("hello", folder)
    store.release("hello", "model-a", "Owner", "second", folder)
    assert store.load("hello", folder).text == "Say goodbye.\n"


def test_unknown_prompt_is_refused(folder):
    with pytest.raises(store.NotReleased):
        store.load("missing", folder)


def test_windows_line_endings_keep_the_same_version(folder):
    before = store.load("hello", folder).version
    (folder / "hello.txt").write_bytes(b"Say hello.\r\n")
    assert store.load("hello", folder).version == before


CASE = {"script": "latin", "must": ["7"], "never": ["**"]}


@pytest.mark.parametrize("case,reply,count", [
    (CASE, "Within 7 days.", 0),
    (CASE, "Within **7** days.", 1),
    (CASE, "Within a week.", 1),
    (CASE, "৭ দিন", 2),
    ({"exact": "HANDOFF"}, "HANDOFF\n", 0),
    ({"exact": "HANDOFF"}, "HANDOFF. Sorry!", 1),
])
def test_problems(case, reply, count):
    assert len(replay.problems(case, reply)) == count


class FakeClient:
    def __init__(self, *replies):
        self.replies = list(replies)

    def ask(self, question, system=None):
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return Reply(reply, "stop", "fake", 1, 1, 0, None, 0.1)


def test_one_bad_run_out_of_three_is_a_problem():
    client = FakeClient("7 days", "**7** days", "7 days")
    assert replay.run(client, "s", CASE | {"message": "m"}, 3) == ["contains '**'"]


def test_failed_call_is_not_a_pass():
    client = FakeClient(LLMError("timeout", "x"))
    assert replay.run(client, "s", CASE | {"message": "m"}, 1) == ["call failed: timeout"]


def test_the_shipped_prompt_is_the_released_one():
    assert store.load("support_reply").text


def test_regression_ids_are_unique():
    lines = replay.CASES.read_text(encoding="utf-8").splitlines()
    ids = [json.loads(line)["id"] for line in lines]
    assert len(ids) == len(set(ids)) == 8
