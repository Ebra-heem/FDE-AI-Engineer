import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "ch06"))
import compare_models as c
from llm_client import LLMError, Reply

SETTINGS = {"requests_per_month": 1000, "bdt_per_usd": 100, "critical_label": "payment"}
PRICE = {"input": 1.0, "output": 2.0}


class FakeClient:
    model = "fake"

    def __init__(self, *answers):
        self.answers = list(answers)

    def ask(self, text, system):
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return Reply(answer, "stop", "fake", 100, 50, 0, None, 1.0)


def examples(*labels):
    return [{"id": str(i), "text": "x", "label": x} for i, x in enumerate(labels)]


def test_counts_errors_invalid_labels_and_critical_misses():
    client = FakeClient("payment\n", "Payment.", LLMError("timeout", "x"), "other")
    results = c.run_model(client, examples("payment", "payment", "payment", "other"))
    summary = c.summarize(results, PRICE, SETTINGS)
    assert (summary["correct"], summary["invalid"], summary["critical_missed"]) == (2, 2, 2)


def test_monthly_cost():
    results = c.run_model(FakeClient("other"), examples("other"))
    # (100 x 1 + 50 x 2) / 1M x 1000 requests x 100 BDT
    assert c.summarize(results, PRICE, SETTINGS)["monthly_bdt"] == pytest.approx(20)


def test_all_calls_failed_still_gives_a_summary():
    results = c.run_model(FakeClient(LLMError("server", "x")), examples("other"))
    assert c.summarize(results, PRICE, SETTINGS)["p50"] is None


def test_interval_shrinks_with_more_examples():
    low, high = c.interval(17, 20)
    assert (round(low, 2), round(high, 2)) == (0.64, 0.95)
    low_many, high_many = c.interval(170, 200)
    assert high_many - low_many < high - low


def test_percentile_uses_nearest_rank():
    assert c.percentile(range(1, 21), 0.95) == 19
    assert c.percentile([5], 0.95) == 5


def test_unknown_label_in_the_data_is_rejected(tmp_path):
    path = tmp_path / "x.jsonl"
    path.write_text(json.dumps({"id": "1", "text": "x", "label": "late"}), "utf-8")
    with pytest.raises(ValueError):
        c.read_examples(path)
