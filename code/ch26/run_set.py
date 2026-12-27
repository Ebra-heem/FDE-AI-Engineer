"""Ask the questions of one set and grade the answers with the rule of chapter 25.

Usage: python run_set.py v4 tune 5          sets: tune, final, backwards
       python run_set.py v4 tune --grade    grade saved answers again
"""

import datetime
import json
import os
import sys

from clean import HERE, read_jsonl
from golden import FILE, notices, problems
from grading import interval, missing
from llm_client import LLMClient


def load(name: str) -> list[dict]:
    if name == "backwards":
        return read_jsonl(HERE / "backwards.jsonl")
    cases = read_jsonl(FILE)
    if found := problems(cases, notices()):
        sys.exit("fix the golden set first:\n  " + "\n  ".join(found))
    return [c for c in cases if c["split"] == name]


def ask(version: str, name: str, cases: list[dict], runs: int) -> None:
    if name == "final":  # every look at the final set is on record
        note = {"when": datetime.datetime.now().isoformat(timespec="minutes")}
        note |= {"prompt": version, "model": os.environ["MODEL"]}
        with (HERE / "final_log.jsonl").open("a", encoding="utf-8") as log:
            log.write(json.dumps(note) + "\n")
    head = (HERE / f"prompt_{version}.txt").read_text(encoding="utf-8")
    system, client = head + "\n".join(notices().values()), LLMClient(timeout=120)
    (HERE / "runs").mkdir(exist_ok=True)
    with (HERE / "runs" / f"{version}-{name}.jsonl").open(
        "w", encoding="utf-8"
    ) as out:
        for run in range(1, runs + 1):
            for c in cases:  # an LLMError stops everything: no half scores
                answer = client.ask(c["question"], system=system).text
                row = {"id": c["id"], "run": run, "answer": answer}
                out.write(json.dumps(row, ensure_ascii=False) + "\n")


def grade(version: str, name: str, cases: list[dict]) -> dict[str, list[bool]]:
    phrases = json.loads((HERE / "phrases.json").read_text(encoding="utf-8"))
    must = {c["id"]: c["must"] for c in cases}
    result = {c["id"]: [] for c in cases}
    for row in read_jsonl(HERE / "runs" / f"{version}-{name}.jsonl"):
        if row["id"] not in must:
            continue  # a case that has since moved to the other set
        ok = not missing(row["answer"], must[row["id"]], phrases)
        result[row["id"]].append(ok)
    if empty := [cid for cid, runs in result.items() if not runs]:
        sys.exit(f"no answers for {empty}: the set has grown, ask again")
    return result


def main(version: str, name: str, how: str) -> None:
    cases = load(name)
    if how != "--grade":
        ask(version, name, cases, int(how))
    result = grade(version, name, cases)
    good = [cid for cid, runs in result.items() if all(runs)]
    low, high = interval(len(good), len(result))
    print(
        f"{version} on {name}: {len(good)} of {len(result)} passed every run", end=""
    )
    print(f" ({len(good) / len(result):.0%}, 95% interval {low:.0%} to {high:.0%})")
    for c in cases:
        runs = result[c["id"]]
        if not all(runs):
            print(f"  {c['id']} {sum(runs)} of {len(runs)}  {c['question']}")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
