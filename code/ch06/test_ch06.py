import json
import threading
from http.server import ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient

import mock_server
import run_prompts
import service
from llm_client import LLMClient, LLMError


@pytest.fixture(autouse=True)
def mock_api(monkeypatch):
    mock_server.COUNTER = mock_server.itertools.count(1)
    server = ThreadingHTTPServer(("127.0.0.1", 0), mock_server.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("OPENAI_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("MODEL", "mock-ok")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setenv("SERVICE_TOKEN", "test-token")
    yield
    server.shutdown()
    server.server_close()


def calls_made():
    return next(mock_server.COUNTER) - 1


def test_success_returns_text_usage_and_request_id():
    reply = LLMClient().ask("ফেরত পেতে কী লাগবে?", system="Be brief.")
    assert reply.usable
    assert "ফেরত পেতে কী লাগবে?" in reply.text
    assert reply.input_tokens > 0
    assert reply.request_id == "req-mock-1"


def test_temporary_429_is_retried():
    assert LLMClient("mock-busy").ask("hi").usable
    assert calls_made() == 2


@pytest.mark.parametrize("model, kind, calls", [
    ("mock-broke", "billing", 1),
    ("mock-down", "server", 2),
])
def test_failures_have_a_kind(model, kind, calls):
    with pytest.raises(LLMError) as caught:
        LLMClient(model, max_retries=1).ask("hi")
    assert caught.value.kind == kind
    assert calls_made() == calls


def test_timeout_is_not_reported_as_connection_error():
    with pytest.raises(LLMError) as caught:
        LLMClient("mock-slow", timeout=0.3, max_retries=0).ask("hi")
    assert caught.value.kind == "timeout"


def test_wrong_key_is_not_retried(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "bad-key")
    with pytest.raises(LLMError) as caught:
        LLMClient().ask("hi")
    assert caught.value.kind == "auth"
    assert calls_made() == 1


def test_unreachable_server_is_a_connection_error(monkeypatch):
    monkeypatch.setenv("OPENAI_BASE_URL", "http://127.0.0.1:1/v1")
    with pytest.raises(LLMError) as caught:
        LLMClient(max_retries=0).ask("hi")
    assert caught.value.kind == "connection"


def test_cut_reply_is_not_usable():
    reply = LLMClient("mock-length").ask("hi")
    assert not reply.usable
    assert (reply.finish_reason, reply.reasoning_tokens) == ("length", 50)


def test_logs_do_not_contain_the_question(caplog):
    caplog.set_level("INFO", logger="llm_client")
    LLMClient().ask("my phone is 01700000000")
    assert "llm_call ok" in caplog.text
    assert "01700000000" not in caplog.text


def test_batch_continues_where_it_stopped(tmp_path):
    target = tmp_path / "answers.jsonl"
    prompts = [{"id": "N-1", "prompt": "a"}, {"id": "N-2", "prompt": "b"}]
    assert run_prompts.run(prompts[:1], target, LLMClient()) == (1, [])
    assert run_prompts.run(prompts, target, LLMClient()) == (1, [])
    rows = [json.loads(x) for x in target.read_text("utf-8").splitlines()]
    assert [row["id"] for row in rows] == ["N-1", "N-2"]


def test_batch_reports_unusable_and_stops_on_billing(tmp_path):
    target = tmp_path / "answers.jsonl"
    prompts = [{"id": "N-1", "prompt": "a"}, {"id": "N-2", "prompt": "b"}]
    saved, problems = run_prompts.run(prompts, target, LLMClient("mock-length"))
    assert (saved, len(problems)) == (0, 2)
    with pytest.raises(LLMError):
        run_prompts.run(prompts, target, LLMClient("mock-broke"))


def post(token="test-token", question="Where is my order?", model="mock-ok"):
    service.app.dependency_overrides[service.get_client] = (
        lambda: LLMClient(model, max_retries=0))
    return TestClient(service.app).post(
        "/v1/answers", json={"question": question},
        headers={"Authorization": f"Bearer {token}"})


def test_service_checks_token_input_and_failure():
    assert post().json()["answer"] == "Mock answer to: Where is my order?"
    assert post(token="wrong").status_code == 401
    assert post(question="").status_code == 422
    failed = post(model="mock-down")
    assert failed.status_code == 503
    assert "overloaded" not in failed.text
