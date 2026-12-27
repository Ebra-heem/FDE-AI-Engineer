import numpy as np
import pytest

from fuse import lead_with, rrf
from keyword_search import BM25, code_lane
from llm_client import LLMError, Reply
from rerank import LLMReranker
from retriever import Retriever
from words import codes, trigrams, words

PARCELS = ["PO-77140: late, rain", "PO-771405: late, no answer", "PO-88210: delivered"]


@pytest.mark.parametrize("question", [
    "What happened to PO-77140?", "po-77140 kothay", "PO-৭৭১৪০ কোথায়?", "(PO-77140)"])
def test_a_code_is_found_however_it_is_written(question):
    assert code_lane(question, PARCELS) == [0]  # and never the longer PO-771405


def test_no_code_means_an_empty_lane():
    assert code_lane("late parcels in 2026", PARCELS) == []
    assert codes("ফি ৫০০ টাকা, CSE-2203") == ["cse-2203"]


def test_both_spellings_of_a_letter_meet():
    assert words("ব\u09dfস") == words("ব\u09af\u09bcস")
    assert words("সিজিপিএ ৩.৭৫!") == ["সিজিপিএ", "3.75"]


def test_trigrams_see_through_a_bangla_ending():
    a, b = set(trigrams("পরীক্ষা")), set(trigrams("পরীক্ষার"))
    assert not set(words("পরীক্ষা")) & set(words("পরীক্ষার"))
    assert len(a & b) / len(a) > 0.8


def test_bm25_prefers_rare_words_and_short_texts():
    index = BM25(["fee fee exam", "fee library", "fee bus", "fee bus and a very long tail of words"])
    assert index.search("fee library", 4)[0] == 1
    assert index.search("bus", 4) == [2, 3]
    assert index.search("cricket", 4) == []


def test_rrf_rewards_agreement():
    assert rrf([["a", "b", "c"], ["b", "d"]])[0] == "b"
    assert set(rrf([["a", "b"], ["c"]])) == {"a", "b", "c"}
    assert rrf([["a", "b"], []]) == ["a", "b"]
    assert lead_with(["x"], ["a", "x"]) == ["x", "a"]


class FakeEmbedder:
    name = "fake"

    def embed(self, texts):
        raw = np.array([[1.0, "late" in t, "delivered" in t] for t in texts], float)
        return raw / np.linalg.norm(raw, axis=1, keepdims=True)


class Backwards:
    def order(self, question, texts):
        self.seen = list(texts)
        return self.seen[::-1]


ITEMS = [{"id": f"D-{n}", "text": text} for n, text in enumerate(PARCELS)]


def test_exact_code_leads_even_when_vectors_disagree():
    assert Retriever(ITEMS, FakeEmbedder()).search("delivered? PO-77140", k=1) == ["D-0"]


def test_reranker_sees_the_wide_list_and_we_keep_the_best():
    judge = Backwards()
    result = Retriever(ITEMS, FakeEmbedder(), judge).search("late", k=1, wide=3)
    assert len(judge.seen) == 3 and result == [judge.seen[-1]]


class FakeClient:
    def __init__(self, reply):
        self.reply = reply

    def ask(self, question, system=None):
        if isinstance(self.reply, Exception):
            raise self.reply
        return Reply(self.reply, "stop", "fake", 1, 1, 0, None, 0.0)


@pytest.mark.parametrize("reply, expected", [
    ('["c", "a"]', ["c", "a", "b"]),
    ('Sure: ["zz", "b", "b", 7]', ["b", "a", "c"]),  # invented, repeated and wrong type
    ("I like b most", ["a", "b", "c"]),
    ("[broken", ["a", "b", "c"]),
    (LLMError("server", "down"), ["a", "b", "c"]),
])
def test_llm_judge_can_only_reorder(reply, expected):
    texts = {"a": "one", "b": "two", "c": "three"}
    assert LLMReranker(FakeClient(reply)).order("q", texts) == expected
