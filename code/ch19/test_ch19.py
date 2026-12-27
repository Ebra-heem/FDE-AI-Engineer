import os

import numpy as np
import psycopg
import pytest

from caller import Caller, Directory
from secure_store import acting_as, connect_owner, connect_reader, read_document, search, sync

database = pytest.mark.skipif("TEST_OWNER_DATABASE_URL" not in os.environ, reason="needs PostgreSQL")

ITEMS = [{"id": "open", "acl": ["everyone"], "text": "fee rules"},
         {"id": "salary", "acl": ["accounts"], "text": "fee salary"},
         {"id": "exam", "acl": ["teachers"], "text": "exam"},
         {"id": "honorarium", "acl": ["teachers", "accounts"], "text": "salary exam"}]
STUDENT = Caller("s", "uni", frozenset({"everyone", "students"}))
TEACHER = Caller("t", "uni", frozenset({"everyone", "teachers"}))
CLERK = Caller("c", "uni", frozenset({"everyone", "accounts"}))
STRANGER = Caller("x", "shop", frozenset({"everyone", "accounts"}))
NOBODY = Caller("n", "uni", frozenset())


class WordEmbedder:
    name = "words"

    def __init__(self):
        self.seen = []

    def embed(self, texts):
        self.seen += texts
        raw = np.full((len(texts), 768), 0.001, np.float32)
        for row, text in enumerate(texts):
            for column, word in enumerate(["fee", "salary", "exam"]):
                raw[row, column] += text.count(word)
        return raw / np.linalg.norm(raw, axis=1, keepdims=True)


@pytest.fixture
def owner(monkeypatch):
    monkeypatch.setenv("OWNER_DATABASE_URL", os.environ["TEST_OWNER_DATABASE_URL"])
    monkeypatch.setenv("READER_DATABASE_URL", os.environ["TEST_READER_DATABASE_URL"])
    with connect_owner() as db:
        db.execute("TRUNCATE documents, sync_runs")
        sync(db, "uni", ITEMS, WordEmbedder())
        yield db


@pytest.fixture
def reader(owner):
    with connect_reader() as db:
        yield db


def ids(db, caller, **more):
    return {hit.id for hit in search(db, caller, "salary", WordEmbedder(), k=10, **more)}


@database
@pytest.mark.parametrize("caller, expected", [
    (STUDENT, {"open"}),
    (TEACHER, {"open", "exam", "honorarium"}),
    (CLERK, {"open", "salary", "honorarium"}),
    (STRANGER, set()),
    (NOBODY, set()),
])
def test_everyone_sees_exactly_their_own_documents(reader, caller, expected):
    assert ids(reader, caller) == expected


@database
def test_forgotten_filter_is_caught_by_the_database(reader):
    query = "SELECT id FROM documents"
    assert reader.execute(query).fetchall() == []  # nobody said who is asking
    with acting_as(reader, STUDENT):
        assert reader.execute(query).fetchall() == [("open",)]


@database
def test_identity_does_not_stay_on_a_pooled_connection(reader):
    ids(reader, CLERK)
    assert reader.execute("SELECT id FROM documents").fetchall() == []
    with pytest.raises(ZeroDivisionError), acting_as(reader, CLERK):
        1 / 0
    assert reader.execute("SELECT id FROM documents").fetchall() == []


@database
def test_application_cannot_write_or_connect_as_owner(reader, monkeypatch):
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        reader.execute("UPDATE documents SET acl = '{everyone}'")
    monkeypatch.setenv("READER_DATABASE_URL", os.environ["TEST_OWNER_DATABASE_URL"])
    with pytest.raises(RuntimeError, match="skips the policies"):
        connect_reader()


@database
def test_changed_acl_arrives_without_new_embeddings(owner, reader):
    embedder = WordEmbedder()
    items = [{**i, "acl": ["accounts"]} if i["id"] == "honorarium" else i for i in ITEMS]
    assert sync(owner, "uni", items, embedder) == {"embedded": 0, "acl_changed": 1, "deleted": 0}
    assert embedder.seen == [] and "honorarium" not in ids(reader, TEACHER)


@database
def test_withdrawn_right_survives_a_failing_embedder(owner, reader):
    class Broken(WordEmbedder):
        def embed(self, texts):
            raise ConnectionError("embedding service is down")

    items = [{**ITEMS[0], "text": "new text"}, {**ITEMS[1], "acl": ["board"]}, ITEMS[3]]
    with pytest.raises(ConnectionError):
        sync(owner, "uni", items, Broken())
    assert ids(reader, CLERK) == {"open", "honorarium"}  # salary is already closed
    assert ids(reader, TEACHER) == {"open", "honorarium"}  # exam is already gone


@database
def test_one_tenant_cannot_touch_another(owner, reader):
    sync(owner, "shop", [{"id": "salary", "acl": ["accounts"], "text": "salary"}], WordEmbedder())
    assert ids(reader, STRANGER) == {"salary"}
    assert ids(reader, CLERK) == {"open", "salary", "honorarium"}
    assert owner.execute("SELECT count(*) FROM documents WHERE id = 'salary'").fetchone() == (2,)


@database
def test_citation_link_checks_permission_again(reader):
    assert read_document(reader, CLERK, "salary") == "fee salary"
    assert read_document(reader, STUDENT, "salary") is None
    assert read_document(reader, STUDENT, "no-such-id") is None


@database
def test_confirm_has_the_last_word(reader):
    asked = []

    def confirm(caller, found):
        asked.append((caller.user, len(found)))
        return {"open"}

    assert ids(reader, CLERK, confirm=confirm) == {"open"} and asked == [("c", 3)]


@database
@pytest.mark.parametrize("item", [
    {"id": "X", "text": "x"}, {"id": "X", "text": "x", "acl": []},
    {"id": "X", "text": "x", "acl": "everyone"}, {"id": "X", "text": "x", "acl": ["a,everyone"]}])
def test_document_without_a_usable_acl_is_refused(owner, item):
    with pytest.raises(ValueError, match="no usable acl"):
        sync(owner, "uni", [*ITEMS, item], WordEmbedder())


def test_group_names_cannot_smuggle_a_second_group():
    with pytest.raises(ValueError):
        Caller("x", "uni", frozenset({"students,accounts"}))


def test_directory_refuses_people_who_left():
    directory = Directory("people.json")
    assert directory.caller("rafi").groups == {"everyone", "students"}
    for user in ("oldclerk", "nobody"):
        with pytest.raises(PermissionError):
            directory.caller(user)
