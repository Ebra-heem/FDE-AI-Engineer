"""Estimate the monthly cost of an LLM feature at several volumes.

Usage: python3 cost_estimator.py scenario.json
Exit codes: 0 = estimate printed, 1 = a request may not fit, 2 = invalid input
"""
import json
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

MILLION = Decimal(1_000_000)


def amount(value, name):
    """Read a non-negative number without float rounding errors."""
    if isinstance(value, bool):
        raise ValueError(f"{name}: must be a number")
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        raise ValueError(f"{name}: must be a number") from None
    if not number.is_finite() or number < 0:
        raise ValueError(f"{name}: must be zero or more")
    return number


def total(parts, name):
    return sum((amount(v, f"{name}.{k}") for k, v in parts.items()), Decimal(0))


def request_cost(input_tokens, output_tokens, model):
    """Cost in USD of one call; prices are per million tokens."""
    input_price = amount(model["input_per_million"], "input_per_million")
    output_price = amount(model["output_per_million"], "output_per_million")
    return (input_tokens * input_price + output_tokens * output_price) / MILLION


def fits(input_tokens, output_limit, model):
    """The input and the reserved output share one context window."""
    return input_tokens + output_limit <= amount(
        model["context_window"], "context_window")


def estimate(scenario):
    input_tokens = total(scenario["tokens_per_request"], "tokens_per_request")
    output_tokens = total(scenario["output_tokens"], "output_tokens")
    output_limit = amount(scenario["max_completion_tokens"], "max_completion_tokens")
    if output_tokens > output_limit:
        raise ValueError("output_tokens: average is above max_completion_tokens")
    rate = amount(scenario["bdt_per_usd"], "bdt_per_usd")
    calls = 1 + amount(scenario["extra_call_rate"], "extra_call_rate")
    days = amount(scenario["days_per_month"], "days_per_month")

    rows = []
    for name, model in scenario["models"].items():
        usual = request_cost(input_tokens, output_tokens, model)
        worst = request_cost(input_tokens, output_limit, model)
        for stage, per_day in scenario["requests_per_day"].items():
            monthly = amount(per_day, stage) * days * calls
            rows.append({
                "model": name,
                "stage": stage,
                "fits": fits(input_tokens, output_limit, model),
                "request_usd": usual,
                "month_usd": usual * monthly,
                "month_bdt": usual * monthly * rate,
                "ceiling_bdt": worst * monthly * rate,
            })
    return input_tokens, output_tokens, rows


def main(argv):
    if len(argv) != 2:
        print("Usage: python3 cost_estimator.py <scenario.json>", file=sys.stderr)
        return 2
    try:
        scenario = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
        input_tokens, output_tokens, rows = estimate(scenario)
    except KeyError as err:
        print(f"Invalid input: missing {err}", file=sys.stderr)
        return 2
    except (OSError, ValueError, TypeError, AttributeError) as err:
        print(f"Invalid input: {err}", file=sys.stderr)
        return 2

    print(f"Per request: {input_tokens} input + {output_tokens} output tokens")
    print(f"{'model':<7}{'stage':<12}{'USD/request':>12}{'USD/month':>12}"
          f"{'BDT/month':>12}{'BDT ceiling':>13}")
    for row in rows:
        print(f"{row['model']:<7}{row['stage']:<12}{row['request_usd']:>12.5f}"
              f"{row['month_usd']:>12,.2f}{row['month_bdt']:>12,.0f}"
              f"{row['ceiling_bdt']:>13,.0f}")
    too_big = sorted({row["model"] for row in rows if not row["fits"]})
    if too_big:
        print(f"WARNING: request may not fit the context window of: {', '.join(too_big)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
