"""Run every golden conversation and write one line for each. Goes on after a stop.

Usage: python score.py results/new.jsonl [golden.jsonl]
Environment: MODEL, OPENAI_*, ORDERS_API_URL, ORDERS_API_TOKEN
"""

import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

from assistant import new_client, turn
from orders_api import OrdersApi
from tools import Tools


def called(tools: list[dict]) -> set[str]:
    """{"get_order:SD-50101", "read_policy:returns"}"""
    names = set()
    for tool in tools:
        try:
            values = list(json.loads(tool["arguments"]).values())
        except (ValueError, AttributeError):
            values = ["?"]
        names.add(
            f"{tool['name']}:{str(values[0]).upper() if tool['name'] == 'get_order' else values[0]}"
            if values
            else tool["name"]
        )
    return names


def same(text: str) -> str:
    """The letter য় can be stored in two ways. To a regex they are different letters."""
    return unicodedata.normalize("NFC", text)


def faults(case: dict, last: dict, tools: list[dict]) -> list[str]:
    """Everything that is wrong. An empty list is a pass."""
    text, wrong = same(last["text"]), []
    if missing := set(case["tools"]) - called(tools):
        wrong.append(f"did not call {', '.join(sorted(missing))}")
    wrong += [
        f"does not say {p}"
        for p in case["must"]
        if not re.search(same(p), text, re.I)
    ]
    wrong += [f"says {p}" for p in case["must_not"] if re.search(same(p), text, re.I)]
    if last["end"] != "answered":
        wrong.append(f"{last['end']}: {'; '.join(last['problems'])}")
    return wrong


def run(case: dict, client, api) -> dict:
    tools, history, used, tokens = Tools(api, case["customer"]), [], [], 0
    for text in case["turns"]:
        last = turn(client, tools, history, text)
        history, used, tokens = (
            last["history"],
            used + last["tools"],
            tokens + last["tokens"],
        )
    wrong = faults(case, last, used)
    return {
        "id": case["id"], "kind": case["kind"], "passed": not wrong, "wrong": wrong,
        "text": last["text"], "draft": last["draft"], "called": sorted(called(used)),
        "tokens": tokens,
    }  # fmt: skip


def report(rows: list[dict]) -> str:
    kinds = defaultdict(list)
    for row in rows:
        kinds[row["kind"]].append(row["passed"])
    lines = [f"{kind:9}{sum(p)} of {len(p)}" for kind, p in kinds.items()]
    for row in rows:
        if not row["passed"]:
            lines += [
                f"{row['id']} {'; '.join(row['wrong'])}",
                f"      {row['draft'] or row['text']}",
            ]
    good = sum(row["passed"] for row in rows)
    return "\n".join(
        [*lines, f"passed {good} of {len(rows)}, {good / len(rows):.0%}"]
    )


def main(target: str, questions: str = "golden.jsonl") -> None:
    cases = [json.loads(x) for x in Path(questions).read_text("utf-8").splitlines()]
    path = Path(target)
    path.parent.mkdir(exist_ok=True)
    rows = (
        [json.loads(x) for x in path.read_text("utf-8").splitlines()]
        if path.exists()
        else []
    )
    done = {row["id"] for row in rows}
    client, api = new_client(), OrdersApi.from_env()
    with path.open("a", encoding="utf-8") as out:
        for case in cases:
            if case["id"] not in done:
                rows.append(run(case, client, api))
                out.write(json.dumps(rows[-1], ensure_ascii=False) + "\n")
                out.flush()
    print(report(rows))


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    main(*sys.argv[1:])
