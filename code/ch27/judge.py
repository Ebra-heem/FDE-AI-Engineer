"""Let a model grade a free-text answer against an approved reference answer.

Usage: python judge.py "question" "reference answer" "candidate answer"
"""

import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import openai

HERE = Path(__file__).parent
SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "judgement",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "reason": {"type": "string"},
                "verdict": {"type": "string", "enum": ["pass", "fail"]},
            },
            "required": ["reason", "verdict"],
            "additionalProperties": False,
        },
    },
}


@dataclass(frozen=True)
class Verdict:
    passed: bool
    reason: str


class NotJudged(Exception):
    """The judge gave no usable verdict. That is not a pass and not a fail."""


class Judge:
    def __init__(self, rubric: str = "rubric.txt", model: str | None = None):
        self.rubric = (HERE / rubric).read_text(encoding="utf-8")
        self.model = model or os.environ["JUDGE_MODEL"]
        self.client = openai.OpenAI(timeout=120)

    def __call__(self, question: str, expected: str, answer: str) -> Verdict:
        parts = {"question": question, "reference": expected, "candidate": answer}
        try:
            reply = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.rubric},
                    {
                        "role": "user",
                        "content": json.dumps(parts, ensure_ascii=False),
                    },
                ],
                response_format=SCHEMA,
                max_completion_tokens=1000,
            )
            data = json.loads(reply.choices[0].message.content or "")
            return Verdict(
                {"pass": True, "fail": False}[data["verdict"]], data["reason"]
            )
        except (openai.APIError, ValueError, KeyError) as err:
            raise NotJudged(str(err)) from err


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    result = Judge()(*sys.argv[1:])
    print("PASS" if result.passed else "FAIL", "-", result.reason)
