"""The same two tests for a bigger model that nobody trained.

Usage: python bigger.py
Environment: OPENAI_API_KEY, MODEL, and optionally OPENAI_BASE_URL.
"""

import json
import os

import openai

from experiment import HERE, LONG, grade_fact, grade_ticket, read, with_list


def exam(client, system: str, rows: list[dict], grade) -> list[list[str]]:
    answers = []
    for row in rows:
        reply = client.chat.completions.create(
            model=os.environ["MODEL"],
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": row["ask"]},
            ],
            max_completion_tokens=500,
        )
        said = (reply.choices[0].message.content or "").strip()
        answers.append([row["ask"], said, grade(row, said)])
    return answers


def main() -> None:
    client = openai.OpenAI(timeout=120)
    result = {
        "tickets": exam(client, LONG, read("tickets_test.jsonl"), grade_ticket),
        "facts": exam(client, with_list(), read("facts_test.jsonl"), grade_fact),
    }
    text = json.dumps(result, ensure_ascii=False, indent=1)
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "bigger.json").write_text(text + "\n", encoding="utf-8")
    for name, answers in result.items():
        marks = [a[2] for a in answers]
        print(name, {m: marks.count(m) for m in sorted(set(marks))})


if __name__ == "__main__":
    main()
