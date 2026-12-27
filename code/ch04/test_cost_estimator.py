import copy
import json
from decimal import Decimal
from pathlib import Path

import pytest

import cost_estimator as c

SCENARIO = json.loads(Path(__file__).with_name("scenario.json").read_text("utf-8"))


def changed(**values):
    scenario = copy.deepcopy(SCENARIO)
    scenario.update(values)
    return scenario


def row(scenario, model, stage):
    return next(r for r in c.estimate(scenario)[2]
                if (r["model"], r["stage"]) == (model, stage))


def test_request_cost_matches_hand_calculation():
    # 3500 x 0.30 / 1M + 400 x 1.50 / 1M
    assert row(SCENARIO, "small", "pilot")["request_usd"] == Decimal("0.00165")


def test_monthly_cost_includes_extra_calls_and_exchange_rate():
    result = row(SCENARIO, "small", "pilot")
    assert result["month_usd"] == Decimal("0.00165") * 300 * 26 * Decimal("1.05")
    assert result["month_bdt"] == result["month_usd"] * 120


def test_cost_grows_in_line_with_volume():
    pilot, public = (row(SCENARIO, "small", s)["month_bdt"] for s in ("pilot", "public"))
    assert public == pilot * 100


def test_ceiling_uses_the_output_cap():
    result = row(SCENARIO, "small", "pilot")
    assert result["ceiling_bdt"] > result["month_bdt"]


def test_window_boundary():
    model = {"context_window": 5500}
    assert c.fits(3500, 2000, model)
    assert not c.fits(3501, 2000, model)


@pytest.mark.parametrize("values", [
    {"bdt_per_usd": "-1"},
    {"bdt_per_usd": "abc"},
    {"bdt_per_usd": "NaN"},
    {"days_per_month": True},
    {"max_completion_tokens": 399},
])
def test_invalid_values_are_rejected(values):
    with pytest.raises(ValueError):
        c.estimate(changed(**values))


def test_exit_codes(tmp_path, capsys):
    path = tmp_path / "s.json"
    for scenario, code in [
        (SCENARIO, 0),
        (changed(max_completion_tokens=31000), 1),
        ({}, 2),
    ]:
        path.write_text(json.dumps(scenario), encoding="utf-8")
        assert c.main(["x", str(path)]) == code
    assert "missing" in capsys.readouterr().err
