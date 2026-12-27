import json

import pytest
from opentelemetry import trace as otel
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
    InMemorySpanExporter,
)

import pipeline
import tracing
from forget import forget
from report import read, summary, warnings

SPANS = InMemorySpanExporter()
provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(SPANS))
otel.set_tracer_provider(provider)
SECRET = "My name is Rahim, 01700-000000"


@pytest.fixture(autouse=True)
def files(tmp_path, monkeypatch):
    monkeypatch.setattr(tracing, "LOG", tmp_path / "trace.jsonl")
    monkeypatch.setattr(tracing, "TEXTS", None)
    SPANS.clear()
    return tmp_path


def lines(path):
    return [json.loads(x) for x in path.read_text("utf-8").splitlines()]


def test_every_step_carries_the_same_id(files, monkeypatch):
    monkeypatch.setattr(pipeline, "ask_model", lambda *a: "Yes.")
    _, rid = pipeline.answer("Is there pickup on Friday?", rid="web-12345678")
    got = lines(files / "trace.jsonl")
    assert [x["step"] for x in got] == ["search", "request"]
    assert {x["rid"] for x in got} == {rid} == {"web-12345678"}


@pytest.mark.parametrize("bad", ["", "short", 'x"}\n{"rid": "fake"', "a" * 99])
def test_a_strange_id_is_replaced(bad):
    assert tracing.Trace(bad).rid.startswith("r-")


def test_the_text_of_the_question_is_not_in_the_trace(files, monkeypatch):
    monkeypatch.setattr(pipeline, "ask_model", lambda *a: SECRET)
    pipeline.answer(f"Is there pickup on Friday? {SECRET}")
    spans = json.dumps([dict(s.attributes) for s in SPANS.get_finished_spans()])
    for text in ((files / "trace.jsonl").read_text("utf-8"), spans):
        assert "Rahim" not in text and "01700" not in text


def test_an_error_is_logged_by_name_only(files):
    with pytest.raises(ValueError):
        with tracing.Trace().step("model"):
            raise ValueError(SECRET)
    (line,) = lines(files / "trace.jsonl")
    (span,) = SPANS.get_finished_spans()
    assert line["error"] == span.attributes["desk.error"] == "ValueError"
    assert not span.status.is_ok and "Rahim" not in json.dumps(line) + span.to_json()


def test_spans_are_nested_and_use_the_common_names():
    trace = tracing.Trace()
    with trace.step("request"):
        with trace.step("model") as note:
            note |= {"model": "m", "in": 10, "out": 2}
    model, request = SPANS.get_finished_spans()
    assert model.parent.span_id == request.context.span_id
    assert model.attributes["gen_ai.usage.input_tokens"] == 10


def test_a_question_without_a_rule_makes_no_call(files):
    text, _ = pipeline.answer("Office koytay bondho hoy?")
    assert text == pipeline.NOT_FOUND
    assert lines(files / "trace.jsonl")[-1]["outcome"] == "not_found"


@pytest.mark.parametrize(
    "question, rule",
    [("৫.৩ কেজি হলে কয় কেজি ধরবেন?", "weight"), ("ferot parcel er taka?", "return")],
)
def test_bangla_and_banglish_find_the_rule(question, rule):
    assert rule in [r["id"] for r in pipeline.search(question)]


def test_report_survives_a_cut_line_and_warns(files):
    whole = {"step": "request", "ms": 5, "app": "a", "prompt": "p"}
    search = {"step": "search", "found": [["cod", 1, 2.0]]}
    rows = [
        whole | {"outcome": "not_found" if n < 10 else "answered"} for n in range(40)
    ]
    text = "\n".join(json.dumps(x) for x in rows + [search]) + '\n{"at": "20'
    (files / "x.jsonl").write_text(text)
    got, broken = read(files / "x.jsonl")
    assert broken == 1
    assert warnings(summary(got)) == ["not_found: 25%, normal is up to 20%"]


def test_forget_removes_only_what_was_asked(files):
    path = files / "texts.jsonl"
    path.write_text('{"rid": "a"}\n{"rid": "b"}\n')
    assert forget(path, lambda line: line["rid"] != "a") == 1
    assert lines(path) == [{"rid": "b"}]
