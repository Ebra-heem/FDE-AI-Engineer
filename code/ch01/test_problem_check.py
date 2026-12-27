import copy
import json
from pathlib import Path

import pytest

from problem_check import find_gaps, main

HERE = Path(__file__).parent
GOOD = json.loads((HERE / "admission_problem.json").read_text(encoding="utf-8"))


def test_complete_statement_has_no_gaps():
    assert find_gaps(GOOD) == []


def test_weak_statement_is_rejected():
    assert main(["problem_check.py", str(HERE / "weak_problem.json")]) == 1


@pytest.mark.parametrize("field", ["data_owner", "handoff_owner"])
def test_blank_required_field_is_reported(field):
    bad = copy.deepcopy(GOOD)
    bad[field] = "   "
    assert any(gap.startswith(field) for gap in find_gaps(bad))


@pytest.mark.parametrize("target", [18, 25, "low", None, True])
def test_unusable_target_is_reported(target):
    bad = copy.deepcopy(GOOD)
    bad["success_metric"]["target"] = target
    assert find_gaps(bad)


def test_missing_file_returns_2():
    assert main(["problem_check.py", "missing.json"]) == 2


def test_top_level_list_is_reported():
    assert find_gaps([]) != []
