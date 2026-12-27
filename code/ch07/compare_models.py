"""Run the same labelled examples on several models and compare them.

Usage: PYTHONPATH=../ch06 python compare_models.py complaints.jsonl models.json
Writes every single answer to results.jsonl for manual review.
"""
import json
import math
import statistics
import sys
from pathlib import Path

from llm_client import LLMClient, LLMError

LABELS = ("delivery", "damaged", "wrong_item", "payment", "other")
SYSTEM = f"""Classify the customer message of an online shop.
Reply with exactly one label and nothing else: {", ".join(LABELS)}.
Use payment for money problems, missing refunds and fraud.
Use wrong_item for a wrong or incomplete order.
Use other when no other label fits."""


def read_examples(path):
    rows = [json.loads(line) for line in
            Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    for row in rows:
        if row["label"] not in LABELS:
            raise ValueError(f"{row['id']}: unknown label {row['label']}")
    if not rows:
        raise ValueError("no examples")
    return rows


def run_model(client, examples):
    """Return one result per example; a failed call counts as a wrong answer."""
    results = []
    for row in examples:
        result = {"id": row["id"], "model": client.model, "expected": row["label"],
                  "got": "", "seconds": None, "input_tokens": 0, "output_tokens": 0}
        try:
            reply = client.ask(row["text"], system=SYSTEM)
        except LLMError as err:
            result["got"] = f"error:{err.kind}"
        else:
            result.update(got=reply.text.strip() if reply.usable
                          else f"error:{reply.finish_reason}",
                          seconds=reply.seconds, input_tokens=reply.input_tokens,
                          output_tokens=reply.output_tokens)
        results.append(result)
    return results


def interval(correct, total, z=1.96):
    """Wilson 95% interval: the range the true rate plausibly lies in."""
    rate = correct / total
    middle = (rate + z * z / (2 * total)) / (1 + z * z / total)
    spread = (z / (1 + z * z / total)
              * math.sqrt(rate * (1 - rate) / total + z * z / (4 * total * total)))
    return middle - spread, middle + spread


def percentile(values, share):
    """Nearest-rank percentile, for example share=0.95."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(share * len(ordered)) - 1)]


def summarize(results, price, settings):
    total = len(results)
    correct = sum(r["got"] == r["expected"] for r in results)
    low, high = interval(correct, total)
    seconds = [r["seconds"] for r in results if r["seconds"] is not None]
    cost = sum(r["input_tokens"] * price["input"]
               + r["output_tokens"] * price["output"] for r in results) / 1e6
    monthly = cost / total * settings["requests_per_month"] * settings["bdt_per_usd"]
    critical = settings["critical_label"]
    return {
        "correct": correct, "total": total, "low": low, "high": high,
        "invalid": sum(r["got"] not in LABELS for r in results),
        "critical_missed": sum(r["expected"] == critical and r["got"] != critical
                               for r in results),
        "p50": statistics.median(seconds) if seconds else None,
        "p95": percentile(seconds, 0.95) if seconds else None,
        "monthly_bdt": monthly,
    }


def main(argv):
    if len(argv) != 3:
        print("Usage: python compare_models.py <examples.jsonl> <models.json>",
              file=sys.stderr)
        return 2
    examples = read_examples(argv[1])
    settings = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
    everything = {}
    for name, price in settings["models"].items():
        results = run_model(LLMClient(name), examples)
        everything[name] = results
        s = summarize(results, price, settings)
        print(f"{name}")
        print(f"  correct          {s['correct']}/{s['total']}"
              f"  (95% interval {s['low']:.0%} to {s['high']:.0%})")
        print(f"  invalid replies  {s['invalid']}")
        print(f"  {settings['critical_label']} missed   {s['critical_missed']}")
        if s["p50"] is not None:
            print(f"  latency          p50 {s['p50']:.2f}s, p95 {s['p95']:.2f}s")
        print(f"  monthly cost     {s['monthly_bdt']:,.0f} BDT")

    print("wrong answers")
    for row in examples:
        got = {name: next(r["got"] for r in results if r["id"] == row["id"])
               for name, results in everything.items()}
        if any(answer != row["label"] for answer in got.values()):
            detail = ", ".join(f"{name}={answer}" for name, answer in got.items())
            print(f"  {row['id']} expected={row['label']}: {detail}")

    with open("results.jsonl", "w", encoding="utf-8") as file:
        for results in everything.values():
            for result in results:
                file.write(json.dumps(result, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
