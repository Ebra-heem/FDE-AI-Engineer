"""Ask every question in three ways and keep the raw replies.

Usage: python measure.py questions.jsonl results/first.jsonl
"""

import json
import sys

from assistant import CONTEXT, EXIT, PLAIN, draft
from model import NoAnswer, chat

ASK = {
    "plain": lambda question: chat(PLAIN + CONTEXT, question),
    "exit": lambda question: chat(EXIT + CONTEXT, question),
    "levels": draft,
}


def main(questions: str, results: str) -> None:
    with open(questions, encoding="utf-8") as file:
        rows = [json.loads(line) for line in file]
    with open(results, "w", encoding="utf-8") as out:
        for version, ask in ASK.items():  # one prompt at a time: servers cache it
            for row in rows:
                try:
                    reply = ask(row["question"])
                except NoAnswer as err:
                    reply = None
                    print(row["id"], version, err, file=sys.stderr)
                line = {"id": row["id"], "version": version, "reply": reply}
                out.write(json.dumps(line, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
