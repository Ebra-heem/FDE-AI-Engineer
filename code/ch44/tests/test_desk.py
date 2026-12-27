import json
import os
import threading
from datetime import datetime
from http.server import ThreadingHTTPServer
from types import SimpleNamespace

import pytest

os.environ.update(
    DESK_TOKEN="t" * 24, TRACKING_TOKEN="dev-token", MODEL="m", OPENAI_API_KEY="x"
)

import check_data  # noqa: E402
import cost  # noqa: E402
import desk  # noqa: E402
import evaluate  # noqa: E402
import service  # noqa: E402
import tracking  # noqa: E402
import watch  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

AUTH = {"Authorization": "Bearer " + "t" * 24}


@pytest.fixture(autouse=True)
def orders(monkeypatch):
    server = ThreadingHTTPServer(("127.0.0.1", 0), tracking.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("TRACKING_URL", f"http://127.0.0.1:{server.server_port}")
    yield
    server.shutdown()


@pytest.fixture
def model(monkeypatch):
    """A model that says what the test wants, and remembers what it was given."""
    box = SimpleNamespace(says=[], given=[])

    def create(**request):
        box.given.append(json.loads(json.dumps(request)))
        said = box.says.pop(0)
        calls = None
        if isinstance(said, dict):
            function = SimpleNamespace(
                name="track_parcel", arguments=json.dumps(said)
            )
            calls, said = [SimpleNamespace(id="c1", function=function)], None
        message = SimpleNamespace(content=said, tool_calls=calls)
        message.model_dump = lambda **_: {"role": "assistant"}
        usage = SimpleNamespace(prompt_tokens=100, completion_tokens=10)
        return SimpleNamespace(
            usage=usage, choices=[SimpleNamespace(message=message)]
        )

    chat = SimpleNamespace(completions=SimpleNamespace(create=create))
    monkeypatch.setattr(desk.openai, "OpenAI", lambda **_: SimpleNamespace(chat=chat))
    return box


def test_tracking_gives_no_phone_number_and_marks_old_scans():
    assert "01700" not in json.dumps(desk.track("DJ-400101"))
    assert desk.track("DJ-400101")["old"] is False
    assert desk.track("dj 400105")["old"] is True


@pytest.mark.parametrize(
    "number, says",
    [
        ("DJ-411111", "no parcel"),
        ("DJ-499999", "does not work"),
        ("../x", "looks like"),
    ],
)
def test_tracking_errors_are_sentences(number, says):
    assert says in desk.track(number)["error"]


def test_code_finds_the_parcel_so_one_call_is_enough(model, monkeypatch):
    monkeypatch.setenv("PLAN", "simple")
    model.says = ["Your parcel is at the Cumilla hub [tracking]."]
    done = desk.draft("Where is dj 400101?")
    assert (done["status"], done["calls"]) == ("ok", 1)
    assert "Cumilla" in model.given[0]["messages"][1]["content"]
    assert "tools" not in model.given[0]


def test_agent_plan_asks_the_tool(model, monkeypatch):
    monkeypatch.setenv("PLAN", "agent")
    monkeypatch.setattr(desk, "search", lambda q: desk.sections()[:2])
    model.says = [{"number": "DJ-400101"}, "At the Cumilla hub [tracking]."]
    done = desk.draft("Where is DJ-400101?")
    assert (done["status"], done["calls"]) == ("ok", 2)


@pytest.mark.parametrize(
    "said, problem",
    [
        ("It is on the way.", "no source"),
        (
            "You get 7000 taka [lost-2].",
            "numbers that its source does not have: 7000",
        ),
        ("See [refund-9].", "unknown source refund-9"),
    ],
)
def test_a_bad_draft_is_held_back(model, monkeypatch, said, problem):
    monkeypatch.setenv("PLAN", "simple")
    model.says = [said]
    done = desk.draft("What if you lose it?")
    assert done["status"] == "held_back" and problem in done["problems"]


def test_bangla_digits_count_as_the_same_number():
    assert (
        desk.problems(
            "সর্বোচ্চ ৫০০০ টাকা [lost-2]",
            {"lost-2": "at most 5000 taka"},
            "haraye gele koto?",
        )
        == []
    )


def test_a_number_from_another_section_is_held_back():
    sources = {
        "charges-1": "every further kg 15 taka",
        "charges-2": "further kg 25 taka",
    }
    assert desk.problems("Each kg costs 15 taka [charges-2].", sources, "")


def test_a_draft_in_the_wrong_language_is_held_back():
    sources = {"hours-1": "Closed on Friday"}
    wrong = desk.problems("Closed on Friday [hours-1].", sources, "শুক্রবার খোলা?")
    assert wrong == ["not in the language of the customer"]
    assert desk.language("parcel kobe pabo") == "Bangla"
    assert desk.language("When will it come?") == "English"


def test_service_needs_the_token():
    client = TestClient(service.app)
    assert client.post("/draft", json={"question": "hello"}).status_code == 401


def test_log_has_no_question_and_off_file_stops_drafts(model, monkeypatch, tmp_path):
    monkeypatch.setenv("PLAN", "simple")
    monkeypatch.setattr(service, "LOG", tmp_path / "log")
    monkeypatch.setattr(service, "OFF", tmp_path / "OFF")
    model.says = ["At the Cumilla hub [tracking]."]
    client = TestClient(service.app)
    ask = {"question": "DJ-400101? call 01712-000000"}
    reply = client.post("/draft", json=ask, headers=AUTH)
    assert reply.json()["status"] == "ok"
    assert "01712" not in service.LOG.read_text()
    service.OFF.touch()
    assert client.post("/draft", json=ask, headers=AUTH).status_code == 503


def test_day_limit(model, monkeypatch, tmp_path):
    monkeypatch.setattr(service, "LOG", tmp_path / "log")
    monkeypatch.setattr(service, "OFF", tmp_path / "OFF")
    monkeypatch.setattr(service, "DAY_LIMIT", 0)
    reply = TestClient(service.app).post(
        "/draft", json={"question": "hi"}, headers=AUTH
    )
    assert reply.status_code == 429


def test_watch_needs_enough_rows_and_names_the_step():
    bad = [{"status": "model_error"}] * 5
    assert watch.alarms(bad) == []
    assert "step 2" in watch.alarms(bad + [{"status": "ok"}] * 20)[0]


def test_cost_by_hand():
    rows = [{"tokens": {"in": 1000, "out": 100}}]
    usd = cost.per_question(rows, {"input": 3.0, "output": 15.0})
    assert usd == pytest.approx(0.0045)
    assert cost.month(usd, 100, 120) == pytest.approx(0.0045 * 100 * 30 * 1.1 * 120)


def test_data_check_counts_old_scans():
    rows = [
        {
            "number": "DJ-300001",
            "status": "in transit",
            "last_scan": "2026-11-20T09:00",
        },
        {
            "number": "DJ-300002",
            "status": "delivered",
            "last_scan": "2026-11-20T09:00",
        },
        {"number": "DJ-300002", "status": "IN_TRNST", "last_scan": ""},
    ]
    found = check_data.tracking(rows, datetime(2026, 12, 1, 9))
    assert found["still moving, old scan"] == found["no scan time"] == 1
    assert found["unknown status"] == found["same number twice"] == 1


def test_every_expected_source_exists():
    ids = {s["id"] for s in desk.sections()} | {"tracking"}
    cases = evaluate.lines("golden.jsonl")
    assert {s for c in cases for s in c["sources"]} <= ids


def test_refusal_is_right_only_without_a_draft():
    case = {"none": True, "must": [], "must_not": [], "sources": []}
    assert not evaluate.faults(case, {"status": "no_draft", "draft": "NO_DRAFT"})
    assert evaluate.faults(
        case, {"status": "held_back", "draft": "x", "problems": []}
    )
