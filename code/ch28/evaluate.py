"""Ask a prompt every golden question, grade the answers, write one score sheet.

Usage: python evaluate.py prompts/v5.txt [--runs 5] [--name v5]
Writes answers/NAME.jsonl and sheets/NAME.json.
Environment: OPENAI_API_KEY, MODEL, and optionally OPENAI_BASE_URL.
Exit code 2 if a complete sheet could not be made.
"""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

from clean import read_jsonl
from golden import FILE, notices, problems
from grading import missing
from llm_client import LLMClient, LLMError

HERE = Path(__file__).resolve().parent
RULE = HERE.parent / "ch26" / "phrases.json"


def digest(*parts: str) -> str:
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:16]


def ask_all(cases, system, model, runs, file: Path, ask) -> list[dict]:
    """Ask what is not on disk yet. A row is reused only for the same input."""
    saved = {}
    if file.exists():
        saved = {(r["key"], r["run"]): r for r in read_jsonl(file)}
    rows = []
    with file.open("a", encoding="utf-8") as out:
        for run in range(1, runs + 1):
            for case in cases:
                key = digest(model, system, case["question"])
                row = saved.get((key, run))
                if row is None:
                    row = {"id": case["id"], "run": run, "key": key}
                    row["answer"] = ask(case["question"])
                    out.write(json.dumps(row, ensure_ascii=False) + "\n")
                    out.flush()  # a crash loses one answer, not the whole run
                rows.append(row)
    return rows


def make_sheet(name, prompt, model, runs, cases, rows, phrases) -> dict:
    must = {c["id"]: c["must"] for c in cases}
    passed = {c["id"]: [] for c in cases}
    for row in rows:
        ok = not missing(row["answer"], must[row["id"]], phrases)
        passed[row["id"]].append(ok)
    return {
        "name": name,
        "prompt": hashlib.sha256(prompt.encode()).hexdigest(),
        "exam": {  # two sheets can be compared only if all of this is equal
            "model": model,
            "runs": runs,
            "notices": digest(*notices().values()),
            "cases": digest(json.dumps([[c["id"], c["question"]] for c in cases])),
            "rule": digest(json.dumps([must, phrases], sort_keys=True)),
        },
        "passed": passed,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("prompt", type=Path)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--name")
    args = parser.parse_args()
    name, model = args.name or args.prompt.stem, os.environ["MODEL"]
    cases = [c for c in read_jsonl(FILE) if c["split"] == "tune"]
    if found := problems(read_jsonl(FILE), notices()):
        print("the golden set is not approved:", *found, sep="\n  ")
        return 2
    prompt = args.prompt.read_text(encoding="utf-8")
    system, client = prompt + "\n".join(notices().values()), LLMClient(timeout=120)

    def ask(question: str) -> str:
        reply = client.ask(question, system=system)
        if not reply.usable:
            raise LLMError("unusable", f"finish_reason={reply.finish_reason}")
        return reply.text

    for folder in ("answers", "sheets"):
        (HERE / folder).mkdir(exist_ok=True)
    file = HERE / "answers" / f"{name}.jsonl"
    try:
        rows = ask_all(cases, system, model, args.runs, file, ask)
    except LLMError as err:
        print(f"no score: {err}. The answers so far are saved; run again.")
        return 2
    phrases = json.loads(RULE.read_text(encoding="utf-8"))
    sheet = make_sheet(name, prompt, model, args.runs, cases, rows, phrases)
    text = json.dumps(sheet, ensure_ascii=False, indent=1)
    (HERE / "sheets" / f"{name}.json").write_text(text + "\n", encoding="utf-8")
    solid = sum(all(runs) for runs in sheet["passed"].values())
    print(f"{name}: {solid} of {len(cases)} questions passed all {args.runs} runs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
