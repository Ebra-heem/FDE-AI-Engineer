import json

import openai
import pytest
from fastapi.testclient import TestClient

import gateway
import names
from redact import luhn, scrub


@pytest.mark.parametrize(
    "text",
    [
        "01712-345678",
        "01712345678",
        "+880 1712-345678",
        "০১৭১২৩৪৫৬৭৮",
        "8801712 345678",
    ],
)
def test_one_phone_number_in_many_clothes(text):
    assert scrub(f"Call {text}.").text == "Call [PHONE_1]."


@pytest.mark.parametrize(
    "text", ["Bill 12500 taka", "2026-12-27", "09600-000333", "৫.৩ কেজি"]
)
def test_ordinary_numbers_stay(text):
    assert scrub(text).text == text


def test_card_needs_a_right_check_digit():
    assert luhn("4111111111111111") and not luhn("4111111111111112")
    assert scrub("4111 1111 1111 1111").text == "[CARD_1]"


def test_same_value_same_mark():
    done = scrub("01712345678, again 01712345678, other 01812345678")
    assert done.text == "[PHONE_1], again [PHONE_1], other [PHONE_2]"


def test_names_with_two_ways_to_write_a_letter():
    done = scrub("আমি জা\u09af\u09bcেদ", ["জা\u09dfেদ"])
    assert done.text == "আমি [PRIVATE_1]"


def test_answer_gets_the_values_back_but_never_a_secret():
    done = scrub("01712345678 password: hunter22")
    text, unknown = done.restore("Call [PHONE_1], [SECRET_1], [EMAIL_7]")
    assert "01712345678" in text and "hunter22" not in text
    assert unknown == ["[EMAIL_7]"]


def test_a_typed_mark_brings_nothing_back():
    done = scrub("[PHONE_1] and 01712345678")
    assert done.text == "(PHONE_1) and [PHONE_1]"


@pytest.fixture
def service(tmp_path, monkeypatch):
    for name, value in (("SERVICE_TOKEN", "t"), ("OPENAI_API_KEY", "k")):
        (tmp_path / name).write_text(value + "\n")
        monkeypatch.setenv(f"{name}_FILE", str(tmp_path / name))
    monkeypatch.setenv("MODEL", "m")
    monkeypatch.setenv("LOCAL_BASE_URL", "http://finder")
    monkeypatch.setenv("AUDIT_FILE", str(tmp_path / "audit.jsonl"))
    monkeypatch.setattr(
        names, "find", lambda text: ["Rahim"] if "Rahim" in text else []
    )
    sent = []

    def model(system, text):
        sent.append(system + text)
        return "We will call [PHONE_1]."

    monkeypatch.setattr(gateway, "ask_model", model)
    client = TestClient(gateway.app, headers={"Authorization": "Bearer t"})
    client.sent, client.audit = sent, tmp_path / "audit.jsonl"
    return client


BODY = {"text": "I am Rahim, 01712-345678", "app": "web_chat"}


def test_nothing_private_goes_out_and_the_visitor_sees_it_again(service):
    assert service.post("/v1/reply", json=BODY).json() == {
        "text": "We will call 01712-345678."
    }
    assert "Rahim" not in service.sent[0] and "01712" not in service.sent[0]


def test_audit_has_no_private_text(service):
    service.post("/v1/reply", json=BODY)
    text = service.audit.read_text("utf-8")
    assert json.loads(text)["removed"] == {"PRIVATE": 1, "PHONE": 1}
    assert "Rahim" not in text and "345678" not in text


def test_when_the_finder_is_down_nothing_is_sent(service, monkeypatch):
    def down(text):
        raise openai.OpenAIError("down")

    monkeypatch.setattr(names, "find", down)
    assert service.post("/v1/reply", json=BODY).status_code == 503
    assert service.sent == []


def test_a_made_up_mark_is_not_shown(service):
    body = {"text": "Where is my parcel?", "app": "web_chat"}
    assert service.post("/v1/reply", json=body).status_code == 503


def test_wrong_token(service):
    headers = {"Authorization": "Bearer x"}
    assert service.post("/v1/reply", json=BODY, headers=headers).status_code == 401
