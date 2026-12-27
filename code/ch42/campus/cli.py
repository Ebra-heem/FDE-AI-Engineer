"""Milestone 1, in the terminal. Only for documents that everybody may read.

python -m campus.cli build docs/all
python -m campus.cli ask "question"
"""

import sys
from pathlib import Path

from . import file_store
from .answer import answer
from .pieces import cut
from .read import Unreadable, read

STORE = Path("store.json")


def build(folder: Path) -> None:
    pieces = []
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        try:
            found = cut(read(path), path.name)
        except Unreadable as err:
            print(f"  !! {path.name}: {err}")
            continue
        print(f"{len(found):4} {path.name}")
        pieces += [(path.name, text) for text in found]
    file_store.save(STORE, pieces)


def show(result: dict) -> str:
    if result["status"] == "answered":
        lines = [f"  {s['file']}: “{s['quote']}”" for s in result["sources"]]
        return "\n".join([result["answer"], *lines])
    if result["status"] == "not_found":
        return "The documents do not say this."
    return f"I am not sure enough to answer. ({result['why']})"


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["build", folder]:
            build(Path(folder))
        case ["ask", question]:
            print(show(answer(question, file_store.search(STORE, question))))
        case _:
            sys.exit(__doc__)
