"""Send every prompt in a JSONL file to the model and save the answers.

Usage: python run_prompts.py prompts.jsonl answers.jsonl
Finished ids are skipped, so the script can be started again after a failure.
Exit codes: 0 = all done, 1 = some prompts have no usable answer, 2 = stopped
"""
import json
import sys
from pathlib import Path

from llm_client import LLMClient, LLMError

# With these errors the next prompt would fail too, so stop at once
STOP_KINDS = {"auth", "billing"}


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def run(prompts: list[dict], target: Path, client: LLMClient) -> tuple[int, list[str]]:
    done = {row["id"] for row in read_jsonl(target)}
    saved, problems = 0, []
    with open(target, "a", encoding="utf-8") as file:
        for row in prompts:
            if row["id"] in done:
                continue
            try:
                reply = client.ask(row["prompt"])
            except LLMError as err:
                if err.kind in STOP_KINDS:
                    raise
                problems.append(f"{row['id']}: {err.kind}")
                continue
            if not reply.usable:
                problems.append(f"{row['id']}: finish_reason={reply.finish_reason}")
                continue
            answer = {"id": row["id"], "answer": reply.text, "model": reply.model,
                      "input_tokens": reply.input_tokens,
                      "output_tokens": reply.output_tokens}
            file.write(json.dumps(answer, ensure_ascii=False) + "\n")
            file.flush()  # keep paid answers even if the next call crashes
            saved += 1
    return saved, problems


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("Usage: python run_prompts.py <prompts.jsonl> <answers.jsonl>",
              file=sys.stderr)
        return 2
    source = Path(argv[1])
    if not source.is_file():
        print(f"File not found: {source}", file=sys.stderr)
        return 2
    try:
        saved, problems = run(read_jsonl(source), Path(argv[2]), LLMClient())
    except LLMError as err:
        print(f"Stopped: {err.kind}. Fix this, then run again.", file=sys.stderr)
        return 2
    print(f"Saved {saved} new answer(s)")
    for problem in problems:
        print(f"No answer for {problem}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
