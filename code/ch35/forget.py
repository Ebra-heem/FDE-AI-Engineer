"""Remove old texts, or every text of the given requests. The trace stays.

Usage: python forget.py texts.jsonl --days 14
       python forget.py texts.jsonl --rid r-9ce1966473 r-148b1f1dce
Run it while nobody writes to the file. In a database this is one DELETE.
"""

import argparse
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path


def forget(path: Path, keep) -> int:
    lines = path.read_text("utf-8").splitlines()
    kept = [line for line in lines if keep(json.loads(line))]
    new = path.with_suffix(".new")
    new.write_text("".join(line + "\n" for line in kept), "utf-8")
    os.replace(new, path)  # either the old file or the new one, never half
    return len(lines) - len(kept)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--days", type=int)
    choice.add_argument("--rid", nargs="+")
    args = parser.parse_args()
    if args.rid:
        gone = forget(args.file, lambda line: line["rid"] not in args.rid)
    else:
        oldest = datetime.now(timezone.utc) - timedelta(days=args.days)
        gone = forget(args.file, lambda x: datetime.fromisoformat(x["at"]) >= oldest)
    print(f"removed {gone}")
