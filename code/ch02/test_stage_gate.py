import copy
import json
from pathlib import Path

import pytest

from stage_gate import check, main

HERE = Path(__file__).parent
SAMPLE = json.loads((HERE / "engagement.json").read_text(encoding="utf-8"))


@pytest.fixture
def engagement():
    return copy.deepcopy(SAMPLE)


def test_missed_pilot_target_blocks_hardening(engagement):
    allowed, lines = check(engagement)
    assert not allowed
    assert "  - correct_reply_rate: target 0.9, actual 0.84" in lines


def test_exact_target_passes(engagement):
    engagement["evidence"]["pilot"]["results"]["correct_reply_rate"] = 0.90
    assert check(engagement)[0]


def test_pilot_may_start_before_pilot_results_exist(engagement):
    engagement["claimed_stage"] = "pilot"
    engagement["evidence"]["pilot"] = {}
    assert check(engagement)[0]


def test_early_gap_blocks_even_if_later_evidence_exists(engagement):
    engagement["evidence"]["pilot"]["results"]["correct_reply_rate"] = 0.95
    engagement["evidence"]["discovery"]["sponsor_approval"] = " "
    assert not check(engagement)[0]


@pytest.mark.parametrize("value", [False, 0, "", [], None])
def test_empty_evidence_is_missing(engagement, value):
    engagement["evidence"]["prototype"]["customer_data_used"] = value
    assert not check(engagement)[0]


def test_text_target_is_rejected(engagement):
    engagement["success_metrics"][0]["target"] = "fast"
    engagement["claimed_stage"] = "prototype"
    assert not check(engagement)[0]


def test_unknown_stage_returns_2(tmp_path, engagement):
    engagement["claimed_stage"] = "launch"
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(engagement), encoding="utf-8")
    assert main(["stage_gate.py", str(path)]) == 2
