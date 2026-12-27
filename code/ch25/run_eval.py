"""Ask every agreed question several times and keep the raw answers.

Usage: python run_eval.py v1          reads prompt_v1.txt, writes runs/v1.jsonl
"""

import hashlib
import json
import sys
from pathlib import Path

from agreement import HERE, AgreementBroken, check
from llm_client import LLMClient, LLMError


def read_jsonl(path: Path) -> list[dict]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def system_prompt(version: str) -> str:
    """All 30 notices fit in the prompt, so this assistant needs no search."""
    own = HERE / f"handbook_{version}.jsonl"  # only when the notices were corrected
    source = own if own.exists() else HERE / "handbook.jsonl"
    notices = [n["text"] for n in read_jsonl(source)]
    head = (HERE / f"prompt_{version}.txt").read_text(encoding="utf-8")
    return head + "\n".join(notices)


def main(version: str) -> None:
    agreed = check()
    runs = json.loads((HERE / "pass_mark.json").read_text())["runs"]
    questions = read_jsonl(HERE / "questions.jsonl")
    system, client = system_prompt(version), LLMClient(timeout=120)
    stamp = {
        "questions": agreed["files"]["questions.jsonl"][:12],
        "prompt": hashlib.sha256(system.encode()).hexdigest()[:12],
    }
    out = HERE / "runs" / f"{version}.jsonl"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", encoding="utf-8", buffering=1) as file:
        for run in range(1, runs + 1):
            for q in questions:
                row = {"id": q["id"], "run": run, **stamp}
                try:
                    reply = client.ask(q["question"], system=system)
                    row |= {"model": reply.model, "answer": reply.text}
                    row["error"] = None if reply.usable else reply.finish_reason
                except LLMError as err:
                    row |= {"answer": "", "error": err.kind}
                file.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"run {run} of {runs} done", flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    try:
        main(sys.argv[1])
    except AgreementBroken as err:
        sys.exit(f"AGREEMENT BROKEN: {err}")
