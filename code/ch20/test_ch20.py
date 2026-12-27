import json
from types import SimpleNamespace as NS

import pytest

import nightly
from agent import run_agent
from compare import grade, truth_for
from courier import DAYS, open_courier
from llm_client import Reply
from router import route, serve
from tools import run_tool

DB, REASON = open_courier()


class ScriptedModel:
    """Plays back prepared turns: a string is an answer, a list is a request for tools."""

    def __init__(self, *turns, repeat=False, finish=None):
        self.turns, self.repeat, self.finish, self.seen = list(turns), repeat, finish, []
        self.chat = NS(completions=NS(create=self.create))

    def create(self, messages, **_):
        self.seen.append([m["role"] for m in messages])
        turn = self.turns[0] if self.repeat else self.turns.pop(0)
        calls = None if isinstance(turn, str) else [
            NS(id=f"c{n}", function=NS(name=name, arguments=json.dumps(args)))
            for n, (name, args) in enumerate(turn)]
        message = NS(content=turn if calls is None else None, tool_calls=calls,
                     model_dump=lambda exclude_none: {"role": "assistant", "content": "..."})
        reason = self.finish or ("tool_calls" if calls else "stop")
        return NS(choices=[NS(finish_reason=reason, message=message)], usage=NS(total_tokens=100))


class FakeClient:
    def __init__(self, text):
        self.text, self.asked = text, []

    def ask(self, question, system=None):
        self.asked.append(question)
        return Reply(self.text, "stop", "fake", 10, 5, 0, None, 0.0)


LOOK = [("get_parcel", {"parcel_id": "DJ-1012"})]


def test_text_without_tools_ends_the_run():
    run = run_agent(ScriptedModel("Good night!"), "m", DB, "bye")
    assert (run.text, run.stopped_by, run.steps, run.calls) == ("Good night!", "answered", 1, [])


def test_every_step_sends_the_whole_history():
    model = ScriptedModel(LOOK, [("get_rider", {"rider_id": "R-4"})], "Nasrin")
    run = run_agent(model, "m", DB, "Who carried DJ-1012?")
    assert run.steps == 3 and run.tokens == 300
    assert [len(roles) for roles in model.seen] == [2, 4, 6]


def test_step_limit_stops_an_endless_run():
    run = run_agent(ScriptedModel(LOOK, repeat=True), "m", DB, "?", max_steps=4)
    assert (run.stopped_by, run.steps, run.text) == ("steps", 4, "")


def test_time_limit_and_cut_off_reply():
    slow = run_agent(ScriptedModel(LOOK, repeat=True), "m", DB, "?", max_seconds=-1)
    assert (slow.stopped_by, slow.steps, slow.calls) == ("seconds", 1, [])
    cut = run_agent(ScriptedModel(LOOK, finish="length"), "m", DB, "?")
    assert (cut.stopped_by, cut.calls) == ("length", [])


@pytest.mark.parametrize("name, arguments, words", [
    ("drop_table", "{}", "unknown tool"),
    ("get_parcel", '{"parcel_id": "1012"}', "bad arguments"),
    ("list_failures", '{"day": "2026-12-14", "hub": "Bogura"}', "bad arguments"),
    ("get_parcel", '{"parcel_id": "DJ-9999"}', "not found")])
def test_tool_problems_are_results(name, arguments, words):
    assert words in json.loads(run_tool(DB, name, arguments))["error"]


def test_chain_is_right_when_the_model_is_right():
    day = DAYS[0]
    failed = [f["parcel_id"] for f in nightly.failures(DB, day)]
    client = FakeClient(json.dumps({i: REASON[i] for i in failed}))
    answer, _ = nightly.report(DB, client, day)
    assert all(grade(answer, truth_for(DB, REASON, day)).values()) and len(client.asked) == 1


@pytest.mark.parametrize("text", ["sorry", "[]", '{"DJ-1012": "bad luck"}', '{"DJ-1012": ["refused"]}'])
def test_bad_model_step_damages_only_its_own_part(text):
    answer, _ = nightly.report(DB, FakeClient(text), DAYS[0])
    right = grade(answer, truth_for(DB, REASON, DAYS[0]))
    assert right == {"delivered": True, "failed": True, "failed_by_hub": True,
                     "failed_by_reason": False}
    assert answer["failed_by_reason"] == {"unsorted": answer["failed"]}


def test_router_sends_only_clear_cases_past_the_agent():
    assert route("DJ-1042 এখন কোথায়?") == ("lookup", "DJ-1042")
    assert route("Where is DJ-১০৪২?") == ("lookup", "DJ-1042")
    assert route("report 2026-12-20") == ("chain", "2026-12-20")
    for question in ("Where are DJ-1200 and DJ-1201?", "DJ-1012 keno deliver hoyni?",
                     "Which hub failed most?"):
        assert route(question) == ("agent", question)


def test_lookup_needs_no_model():
    assert serve(DB, "Where is DJ-1042?") == "DJ-1042: delivered on 2026-12-15, Khulna hub"
    assert serve(DB, "status of DJ-9999") == "DJ-9999: no such parcel"
