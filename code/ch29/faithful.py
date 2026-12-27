"""Ask a judge model whether every statement of an answer is in its passages.

Usage: python faithful.py rerank        reads answers-rerank.jsonl
       python faithful.py --audit       compare the judge with people
The judge never sees the reference answer: this is not about right or wrong.
Environment: OPENAI_API_KEY, JUDGE_MODEL, and optionally OPENAI_BASE_URL.
"""

import json
import os
import sys

import openai

from answer_all import passages
from search_score import BOOK, HERE, read_jsonl

RUBRIC = (HERE / "faithful.txt").read_text(encoding="utf-8")
SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "support",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "statements": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "text": {"type": "string"},
                            "kind": {
                                "type": "string",
                                "enum": ["rule", "conclusion", "gap"],
                            },
                            "source": {"type": "string"},
                            "check": {"type": "string"},
                            "supported": {"type": "boolean"},
                        },
                        "required": ["text", "kind", "source", "check", "supported"],
                        "additionalProperties": False,
                    },
                }
            },
            "required": ["statements"],
            "additionalProperties": False,
        },
    },
}


class NotJudged(Exception):
    """No usable verdict. Never count this as supported."""


def unsupported(statements: list[dict], sent: list[str]) -> list[str]:
    """The judge is checked too: a rule needs a passage that we really sent."""
    return [
        f"{s['text']} ({s['check']})"
        for s in statements
        if not s["supported"]
        or (s["kind"] != "gap" and s["source"].strip("[] ") not in sent)
    ]


def judge(client, model: str, question: str, answer: str, ids, texts) -> list[dict]:
    parts = {"passages": passages(ids, texts), "question": question, "answer": answer}
    try:
        reply = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": RUBRIC},
                {"role": "user", "content": json.dumps(parts, ensure_ascii=False)},
            ],
            response_format=SCHEMA,
            max_completion_tokens=1500,
        )
        return json.loads(reply.choices[0].message.content or "")["statements"]
    except (openai.APIError, ValueError, KeyError) as err:
        raise NotJudged(str(err)) from err


def run(name: str) -> None:
    texts = {n["id"]: n["text"] for n in read_jsonl(BOOK / "ch26/handbook.jsonl")}
    asked = {c["id"]: c["question"] for c in read_jsonl(BOOK / "ch26/golden.jsonl")}
    client, model = openai.OpenAI(timeout=180), os.environ["JUDGE_MODEL"]
    with (HERE / f"faithful-{name}.jsonl").open("w", encoding="utf-8") as out:
        for row in read_jsonl(HERE / f"answers-{name}.jsonl"):
            said = judge(
                client, model, asked[row["id"]], row["answer"], row["hits"], texts
            )
            line = {"id": row["id"], "unsupported": unsupported(said, row["hits"])}
            line["statements"] = said  # keep everything: rules change, answers stay
            out.write(json.dumps(line, ensure_ascii=False) + "\n")
            out.flush()


def audit() -> None:
    """people.jsonl holds what a person decided for the same answers."""
    agree, missed, invented = 0, [], []
    people = {(p["run"], p["id"]): p for p in read_jsonl(HERE / "people.jsonl")}
    verdicts = {
        (name, v["id"]): not v["unsupported"]
        for name in sorted({name for name, _ in people})
        for v in read_jsonl(HERE / f"faithful-{name}.jsonl")
    }
    for key, person in people.items():
        if verdicts[key] == person["faithful"]:
            agree += 1
        else:
            (missed if verdicts[key] else invented).append(" ".join(key))
    print(f"agrees with people on {agree} of {len(people)}")
    print(f"called faithful, but is not: {missed}")
    print(f"called unfaithful, but is faithful: {invented}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    audit() if sys.argv[1] == "--audit" else run(sys.argv[1])
