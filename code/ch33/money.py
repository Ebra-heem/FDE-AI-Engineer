"""Prices in, whole micro-dollars out. 1 USD = 1,000,000 micro-dollars."""

import json
import math
from fractions import Fraction
from pathlib import Path

SHEET = json.loads(Path(__file__).with_name("prices.json").read_text("utf-8"))
MICRO = 1_000_000


def cost(
    model: str, input: int, output: int, cached: int = 0, written: int = 0
) -> int:
    """`cached` and `written` are parts of `input`. Always round up."""
    price = {k: Fraction(str(v)) for k, v in SHEET["models"][model].items()}
    plain = input - cached - written
    if min(plain, cached, written, output) < 0:
        raise ValueError("token counts do not add up")
    # USD per million tokens is the same number as micro-dollars per token
    return math.ceil(
        plain * price["input"]
        + cached * price["cached"]
        + written * price["write"]
        + output * price["output"]
    )


def most(model: str, text: str, max_output: int) -> int:
    """Highest likely cost before the call. Two bytes per token is a safe guess."""
    tokens = len(text.encode("utf-8")) // 2 + 50
    return cost(model, tokens, max_output)


def taka(micro: int) -> float:
    return micro / MICRO * SHEET["bdt_per_usd"]
