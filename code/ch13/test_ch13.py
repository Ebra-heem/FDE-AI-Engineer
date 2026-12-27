from types import SimpleNamespace

import numpy as np
import pytest

from cosine import cosine
from embedder import ApiEmbedder
from evaluate import keyword_top
from search import read_jsonl
from vector_index import VectorIndex, WrongModel

ITEMS = [{"id": "A", "text": "fee fee"}, {"id": "B", "text": "book"}, {"id": "C", "text": "fee book"}]


class WordEmbedder:
    """Counts two words. Enough to test the index without a model."""
    name = "words"

    def __init__(self):
        self.seen = []

    def embed(self, texts):
        self.seen += texts
        raw = np.array([[t.split().count("fee"), t.split().count("book")] for t in texts], float)
        return raw / np.linalg.norm(raw, axis=1, keepdims=True)


def test_cosine_looks_at_direction_not_length():
    assert cosine([1, 2], [10, 20]) == pytest.approx(1)
    assert cosine([1, 0], [0, 5]) == pytest.approx(0)
    with pytest.raises(ValueError):
        cosine([1], [1, 2])


def test_search_orders_by_similarity():
    embedder = WordEmbedder()
    index, embedded = VectorIndex.build(ITEMS, embedder)
    assert embedded == 3
    hits = index.search("fee", embedder)
    assert [hit.id for hit in hits] == ["A", "C", "B"]
    assert hits[0].score == pytest.approx(1)


def test_only_changed_texts_are_embedded_again(tmp_path):
    first, _ = VectorIndex.build(ITEMS, WordEmbedder())
    first.save(tmp_path / "index")
    old = VectorIndex.load(tmp_path / "index")
    embedder = WordEmbedder()
    changed = [ITEMS[0], {"id": "B", "text": "book book fee"}]  # B changed, C deleted
    index, embedded = VectorIndex.build(changed, embedder, old)
    assert (embedded, embedder.seen) == (1, ["book book fee"])
    assert [item["id"] for item in index.items] == ["A", "B"]


def test_other_model_is_refused_and_forces_a_full_rebuild():
    index, _ = VectorIndex.build(ITEMS, WordEmbedder())
    other = WordEmbedder()
    other.name = "words-v2"
    with pytest.raises(WrongModel):
        index.search("fee", other)
    assert VectorIndex.build(ITEMS, other, index)[1] == 3


def test_api_batches_and_restores_order():
    calls = []

    def create(model, input):
        calls.append(len(input))
        data = [SimpleNamespace(index=i, embedding=[float(len(t)), 1.0]) for i, t in enumerate(input)]
        return SimpleNamespace(data=data[::-1])  # deliberately reversed

    client = SimpleNamespace(embeddings=SimpleNamespace(create=create))
    vectors = ApiEmbedder("m", client, batch_size=2).embed(["a", "bbbb", "cc"])
    assert calls == [2, 1]
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1)
    assert vectors[1][0] > vectors[2][0] > vectors[0][0]


def test_keyword_baseline_says_nothing_found():
    assert keyword_top(ITEMS, "Book please") == "B"
    assert keyword_top(ITEMS, "বই") is None


def test_every_expected_answer_exists():
    ids = {item["id"] for item in read_jsonl("handbook.jsonl")}
    questions = read_jsonl("questions.jsonl")
    assert len(ids) == len(questions) == 30
    assert all(answer in ids for q in questions for answer in q["answers"])
