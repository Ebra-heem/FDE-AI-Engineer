import copy

import pytest

from company import Embedder, RateLimited, Source, Store, make_documents


def loaded(work, count=500):
    documents, store = make_documents(count), Store()
    work.sync(Source(documents), Embedder(), store, lambda s: None)
    return documents, store


def correct(store, documents):
    """The index holds exactly these documents, with the right vector and groups."""
    assert set(store.rows) == {d["id"] for d in documents}
    vectors = [Embedder().embed([d["text"]])[0] for d in documents]
    for document, vector in zip(documents, vectors, strict=True):
        row = store.rows[document["id"]]
        assert row["vector"] == vector and sorted(row["groups"]) == sorted(document["groups"])


def test_first_night_uses_full_requests(work):
    documents, store, embedder = make_documents(500), Store(), Embedder()
    result = work.sync(Source(documents), embedder, store, lambda s: None)
    correct(store, documents)
    assert result == {"embedded": 500, "regrouped": 0, "deleted": 0}
    assert embedder.requests == 8  # 500 / 64


def test_a_quiet_night_costs_nothing(work):
    documents, store = loaded(work)
    embedder = Embedder()
    result = work.sync(Source(documents), embedder, store, lambda s: None)
    assert result == {"embedded": 0, "regrouped": 0, "deleted": 0}
    assert embedder.requests == 0 and store.applied == 1


def test_only_the_difference_is_paid(work):
    documents, store = loaded(work)
    documents[3]["text"] += " নতুন নিয়ম।"  # updated_at was not touched
    documents[7]["updated_at"] = "2026-12-20T00:00:00Z"  # touched, but the text is the same
    documents[8]["groups"] = ["finance"]
    documents.append({"id": "NEW", "text": "নতুন নথি", "groups": ["public"], "updated_at": ""})
    del documents[20:25]
    embedder = Embedder()
    result = work.sync(Source(documents), embedder, store, lambda s: None)
    correct(store, documents)
    assert result == {"embedded": 2, "regrouped": 1, "deleted": 5}
    assert (embedder.texts, embedder.requests) == (2, 1)


def test_the_same_text_under_a_new_id_is_free(work):
    documents, store = loaded(work)
    documents[5]["id"] = "RENAMED"
    documents += [{"id": i, "text": "একই লেখা", "groups": ["staff"], "updated_at": ""} for i in "ab"]
    embedder = Embedder()
    work.sync(Source(documents), embedder, store, lambda s: None)
    correct(store, documents)
    assert embedder.texts == 1


def test_busy_source_is_asked_again(work):
    documents, store, waits = make_documents(250), Store(), []
    source = Source(documents, busy=4)
    work.sync(source, Embedder(), store, waits.append)
    correct(store, documents)
    assert waits == [1.5] * 4 and source.calls == 3 + 4  # no page is read twice


def test_a_source_that_stays_busy(work):
    source, store = Source(make_documents(10), busy=99), Store()
    with pytest.raises(RateLimited):
        work.sync(source, Embedder(), store, lambda s: None)
    assert source.calls == 5 and store.applied == 0


@pytest.mark.parametrize("source_breaks, embedder_breaks", [(3, None), (None, 2)])
def test_a_crash_leaves_last_nights_index(work, source_breaks, embedder_breaks):
    documents, store = loaded(work)
    before = copy.deepcopy(store.rows)
    for document in documents[:200]:
        document["text"] += " বদল"
    with pytest.raises(ConnectionError):
        work.sync(Source(documents, breaks_at_page=source_breaks), Embedder(embedder_breaks), store,
                  lambda s: None)
    assert store.rows == before


def test_half_the_documents_are_gone(work):
    documents, store = loaded(work)
    embedder = Embedder()
    changed = [dict(d, text=d["text"] + "!") for d in documents[:250]]
    with pytest.raises(work.ShrinkError):
        work.sync(Source(changed), embedder, store, lambda s: None)
    assert len(store.rows) == 500 and embedder.texts == 0, "check before you pay"
    work.sync(Source(documents[:400]), Embedder(), store, lambda s: None)  # exactly 20% is allowed
    assert len(store.rows) == 400


def test_an_empty_answer_never_empties_the_index(work):
    _, store = loaded(work, 10)
    with pytest.raises(work.ShrinkError):
        work.sync(Source([]), Embedder(), store, lambda s: None)
    assert len(store.rows) == 10
