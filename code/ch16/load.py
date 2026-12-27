"""Read every file on the list, write chunks.jsonl, and report what happened.

Usage: python load.py samples chunks.jsonl
The folder holds manifest.csv with the columns file,title,department.
Exit code 1 means that at least one file needs attention.
"""
import csv
import json
import sys
from pathlib import Path

from chunker import Chunk, make_chunks
from readers import Unreadable, read


def load(folder: Path) -> tuple[list[Chunk], list[tuple[str, int, str]], bool]:
    with open(folder / "manifest.csv", encoding="utf-8-sig", newline="") as file:
        listed = {row["file"]: row for row in csv.DictReader(file)}
    chunks, report, healthy = [], [], True
    for name, row in listed.items():
        try:
            content = read(folder / name)
        except FileNotFoundError:
            report.append((name, 0, "FAILED: on the list, but not in the folder"))
        except Unreadable as problem:
            report.append((name, 0, f"FAILED: {problem}"))
        except Exception as error:  # a corrupt file must not stop the others
            report.append((name, 0, f"FAILED: {type(error).__name__}: {error}"))
        else:
            made = make_chunks(content.parts, name, row["title"], row["department"])
            chunks += made
            report.append((name, len(made), "; ".join(content.warnings) or "ok"))
            continue
        healthy = False
    for path in sorted(folder.iterdir()):
        if path.name not in listed and path.name != "manifest.csv":
            report.append((path.name, 0, "SKIPPED: not on the list"))
            healthy = False
    return chunks, report, healthy


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    chunks, report, healthy = load(Path(argv[1]))
    for name, count, note in report:
        print(f"{name:<18} {count:>4}  {note}")
    print(f"{'total':<18} {len(chunks):>4}  chunks")
    with open(argv[2], "w", encoding="utf-8") as file:
        file.writelines(json.dumps(c.record(), ensure_ascii=False) + "\n" for c in chunks)
    return 0 if healthy else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
