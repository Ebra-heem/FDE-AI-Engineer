import os

import numpy as np
import pytest

import store
from benchmark import recall
from floor import outcome
from make_notices import notices
from store import Hit

WORDS = ["fee", "book", "exam"]
ITEMS = [{"id": "A", "text": "fee fee", "department": "CSE"},
         {"id": "B", "text": "book", "department": "BBA"},
         {"id": "C", "text": "fee book"}]  # no department: for everyone

database = pytest.mark.skipif("TEST_DATABASE_URL" not in os.environ, reason="needs PostgreSQL")


class WordEmbedder:
    """Counts three words. Enough to test the store without a model."""
    name = "words"

    def __init__(self):
        self.seen = []

    def embed(self, texts):
        self.seen += texts
        raw = np.zeros((len(texts), 768), np.float32)
        for row, text in enumerate(texts):
            raw[row, :3] = [text.split().count(word) for word in WORDS]
        return raw / np.linalg.norm(raw, axis=1, keepdims=True)


@pytest.fixture
def db(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", os.environ["TEST_DATABASE_URL"])
    with store.connect() as connection:
        connection.execute("TRUNCATE passages")
        yield connection


@database
def test_nearest_first_and_k(db):
    store.sync(db, ITEMS, WordEmbedder())
    hits = store.search(db, "fee", WordEmbedder(), k=2)
    assert [hit.id for hit in hits] == ["A", "C"]
    assert hits[0].score == pytest.approx(1)


@database
def test_floor_can_return_nothing(db):
    store.sync(db, ITEMS, WordEmbedder())
    assert store.search(db, "exam", WordEmbedder(), floor=0.5) == []
    assert len(store.search(db, "exam", WordEmbedder())) == 3  # without it, noise comes back


@database
def test_department_filter_keeps_shared_passages(db):
    store.sync(db, ITEMS, WordEmbedder())
    hits = store.search(db, "fee", WordEmbedder(), department="BBA")
    assert [hit.id for hit in hits] == ["C", "B"]


@database
def test_sync_embeds_changes_and_deletes_the_rest(db):
    store.sync(db, ITEMS, WordEmbedder())
    embedder = WordEmbedder()
    result = store.sync(db, [ITEMS[0], {"id": "B", "text": "exam", "department": "BBA"}], embedder)
    assert result == {"embedded": 1, "deleted": 1, "total": 2}
    assert embedder.seen == ["exam"]
    assert store.search(db, "exam", embedder)[0].id == "B"


@database
def test_department_change_needs_no_embedding(db):
    store.sync(db, ITEMS, WordEmbedder())
    moved = [{**ITEMS[0], "department": "LAW"}, *ITEMS[1:]]
    assert store.sync(db, moved, WordEmbedder())["embedded"] == 0
    assert "A" not in [hit.id for hit in store.search(db, "fee", WordEmbedder(), department="CSE")]


@database
def test_models_do_not_mix(db):
    store.sync(db, ITEMS, WordEmbedder())
    other = WordEmbedder()
    other.name = "words-v2"
    assert store.search(db, "fee", other) == []


@database
def test_empty_source_does_not_wipe_the_table(db):
    store.sync(db, ITEMS, WordEmbedder())
    with pytest.raises(ValueError):
        store.sync(db, [], WordEmbedder())
    assert len(store.search(db, "fee", WordEmbedder())) == 3


def test_recall_counts_missing_neighbours():
    assert recall([["a", "b"], ["c", "d"]], [["b", "a"], ["c", "x"]]) == 0.75
    assert recall([["a", "b"]], [[]]) == 0


def test_floor_outcomes():
    hits = [Hit("A", 0.6, ""), Hit("B", 0.3, "")]
    assert outcome(hits, ["B"], 0.2) == "found"
    assert outcome(hits, ["B"], 0.5) == "lost"
    assert outcome(hits, [], 0.5) == "noise"
    assert outcome(hits, [], 0.7) == "refused"


def test_notices_repeat_with_the_same_seed():
    first = list(notices(50))
    assert first == list(notices(50))
    assert len({notice["text"] for notice in first}) == 50
