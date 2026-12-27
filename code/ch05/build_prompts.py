"""Turn a file of notices into a file of prompts, one JSON object per line.

Usage: python3 build_prompts.py notices.json prompts.jsonl
Exit codes: 0 = all converted, 1 = some notices skipped, 2 = nothing written
"""
import json
import sys
from pathlib import Path

REQUIRED = ("id", "title", "body", "audience")

TEMPLATE = """Summarize the notice below for {audience}.

Rules:
- Write in Bangla, in at most three sentences.
- Keep every date, time and amount exactly as written.
- If something is not in the notice, do not add it.

Title: {title}
Notice:
{body}"""


def load_notices(path: Path) -> list:
    """Read a JSON file whose top level must be a list."""
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, list):
        raise ValueError("top level must be a list of notices")
    return data


def find_problem(notice: object) -> str | None:
    """Return what is wrong with one notice, or None if it is usable."""
    if not isinstance(notice, dict):
        return "not a JSON object"
    for key in REQUIRED:
        value = notice.get(key)
        if not isinstance(value, str) or not value.strip():
            return f"missing or empty: {key}"
    return None


def make_prompt(notice: dict) -> str:
    fields = {key: notice[key].strip() for key in REQUIRED}
    return TEMPLATE.format(**fields)


def convert(notices: list) -> tuple[list[dict], list[str]]:
    """Return usable records and a message for every skipped notice."""
    records, skipped, seen = [], [], set()
    for position, notice in enumerate(notices, start=1):
        problem = find_problem(notice)
        if problem is None and notice["id"] in seen:
            problem = f"duplicate id: {notice['id']}"
        if problem:
            skipped.append(f"item {position}: {problem}")
            continue
        seen.add(notice["id"])
        records.append({"id": notice["id"], "prompt": make_prompt(notice)})
    return records, skipped


def write_jsonl(path: Path, records: list[dict]) -> None:
    """Write to a temporary file first, so a crash cannot leave half a file."""
    temporary = path.with_name(path.name + ".tmp")
    with open(temporary, "w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
    temporary.replace(path)


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("Usage: python3 build_prompts.py <notices.json> <prompts.jsonl>",
              file=sys.stderr)
        return 2
    source, target = Path(argv[1]), Path(argv[2])
    if source.resolve() == target.resolve():
        print("Error: input and output must be different files", file=sys.stderr)
        return 2
    try:
        records, skipped = convert(load_notices(source))
        if not records:
            raise ValueError("no usable notices")
        write_jsonl(target, records)
    except (OSError, ValueError) as err:
        print(f"Error: {err}", file=sys.stderr)
        return 2

    print(f"Wrote {len(records)} prompt(s) to {target}")
    for message in skipped:
        print(f"Skipped {message}")
    return 1 if skipped else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
