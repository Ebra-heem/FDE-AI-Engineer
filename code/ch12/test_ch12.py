import os
import sys
from pathlib import Path
from types import SimpleNamespace

import psycopg
import pytest
import redis

HERE = Path(__file__).parent
sys.path += [str(HERE.parent / "ch06"), str(HERE.parent / "ch11")]
import assistant
import chat_turn
import history
import stores
from measure import turn
from memory import Memory, compact

CHAT = [message for number in range(1, 13) for message in turn(number)]


class FakeClient:
    def __init__(self, text):
        self.text, self.seen = text, []

    def ask(self, question, system=None):
        self.seen.append(question)
        return SimpleNamespace(text=self.text, usable=bool(self.text))


@pytest.mark.parametrize("keep", range(1, 13))
def test_window_never_breaks_a_pair(keep):
    cut = history.last_turns(CHAT, keep)
    history.check_pairs(cut)
    assert cut[0]["role"] == "user" and cut[-1] == CHAT[-1]


def test_message_window_does_break_a_pair():
    with pytest.raises(ValueError, match="orphan"):
        history.check_pairs(turn(3)[-2:])


def test_unanswered_call_is_found():
    with pytest.raises(ValueError, match="missing"):
        history.check_pairs(turn(3)[:2])


def test_fit_drops_old_turns_or_says_it_cannot():
    kept = history.fit(CHAT, 6, len)
    assert len(kept) <= 6 and kept[-1] == CHAT[-1]
    with pytest.raises(ValueError, match="over the budget"):
        history.fit(CHAT, 1, len)


def test_compact_keeps_new_turns_word_for_word():
    memory = Memory(messages=list(CHAT))
    assert compact(FakeClient("Wants a refund for SD-10233."), memory)
    assert memory.messages == history.last_turns(CHAT, 4)
    prompt = memory.prompt("rules")
    assert prompt[0] == {"role": "system", "content": "rules"}
    assert prompt[1]["role"] == "user" and "refund" in prompt[1]["content"]


def test_lost_order_ids_are_put_back():
    memory = Memory(messages=list(CHAT))
    compact(FakeClient("The customer asked about an order."), memory)
    assert "SD-10233" in memory.summary


def test_old_summary_is_folded_into_the_new_one():
    memory = Memory(summary="Name: Rina, order SD-77777", messages=list(CHAT))
    client = FakeClient("New summary")
    compact(client, memory)
    assert "Rina" in client.seen[0] and "SD-77777" in memory.summary


def test_failed_or_early_summary_changes_nothing():
    memory = Memory(messages=list(CHAT))
    assert not compact(FakeClient(""), memory)
    assert not compact(FakeClient("x"), memory, limit=12)
    assert memory == Memory(messages=CHAT)


@pytest.fixture
def sessions():
    if not os.environ.get("TEST_REDIS_URL"):
        pytest.skip("set TEST_REDIS_URL")
    client = redis.from_url(os.environ["TEST_REDIS_URL"])
    yield stores.Sessions(client, ttl_seconds=60)
    for key in client.scan_iter("chat:TEST-*"):
        client.delete(key)


@pytest.fixture
def transcript():
    if not os.environ.get("TEST_DATABASE_URL"):
        pytest.skip("set TEST_DATABASE_URL")
    with psycopg.connect(os.environ["TEST_DATABASE_URL"], autocommit=True) as conn:
        conn.execute("CREATE SCHEMA test_ch12")
        conn.execute("SET search_path TO test_ch12")
        conn.execute((HERE / "schema.sql").read_text(encoding="utf-8"))
        try:
            yield stores.Transcript(conn)
        finally:
            conn.execute("DROP SCHEMA test_ch12 CASCADE")


def test_session_round_trip_expiry_and_owner(sessions):
    memory = Memory("সারাংশ", list(CHAT))
    sessions.save("TEST-1", "a", memory)
    assert sessions.load("TEST-1", "a") == memory
    assert sessions.load("TEST-2", "a") is None
    assert 0 < sessions.redis.ttl("chat:TEST-1:a") <= 60


def test_second_request_is_refused_while_busy(sessions):
    lock = sessions.lock("TEST-1", "a")
    with pytest.raises(stores.Busy):
        sessions.lock("TEST-1", "a")
    lock.release()
    sessions.lock("TEST-1", "a").release()


def test_transcript_keeps_order_and_owner(transcript):
    transcript.append("C-1", "a", turn(1))
    transcript.append("C-1", "a", turn(3))
    assert transcript.load("C-1", "a") == turn(1) + turn(3)
    assert transcript.load("C-2", "a") == []
    with pytest.raises(PermissionError):
        transcript.append("C-2", "a", turn(2))
    assert transcript.delete("C-2", "a") == 0


def test_delete_everywhere_and_purge(sessions, transcript):
    transcript.append("TEST-1", "a", turn(1))
    transcript.append("TEST-1", "b", turn(1))
    sessions.save("TEST-1", "a", Memory())
    stores.delete_everywhere(sessions, transcript, "TEST-1", "a")
    assert sessions.load("TEST-1", "a") is None and transcript.load("TEST-1", "a") == []
    transcript.conn.execute("UPDATE conversations SET last_used = now() - interval '91 days'")
    assert transcript.purge(90) == 1
    assert transcript.conn.execute("SELECT count(*) FROM messages").fetchone()[0] == 0


def test_one_full_turn_and_rebuild_after_expiry(sessions, transcript, monkeypatch):
    def fake_ask(client, model, toolbox, messages):
        messages += turn(3)[1:]  # a tool call, its result and the answer
        return assistant.Answer("on the way", "done")

    monkeypatch.setattr(assistant, "ask", fake_ask)
    box = SimpleNamespace(customer_id="TEST-1")
    args = (None, None, "m", box, sessions, transcript, "a")
    assert chat_turn.handle(*args, "Where is it?") == "on the way"
    sessions.delete("TEST-1", "a")  # as if the session had expired
    chat_turn.handle(*args, "And now?")
    saved = sessions.load("TEST-1", "a").messages
    assert len(saved) == 8 and saved == transcript.load("TEST-1", "a")
    history.check_pairs(saved)


def test_unfinished_turn_is_stored_without_its_tool_chain(sessions, transcript, monkeypatch):
    def fake_ask(client, model, toolbox, messages):
        messages += turn(3)[1:3]
        return assistant.Answer("Sorry", "too many rounds")

    monkeypatch.setattr(assistant, "ask", fake_ask)
    box = SimpleNamespace(customer_id="TEST-1")
    chat_turn.handle(None, None, "m", box, sessions, transcript, "a", "Where?")
    assert [m["role"] for m in transcript.load("TEST-1", "a")] == ["user", "assistant"]
    sessions.lock("TEST-1", "a").release()  # the lock was given back
