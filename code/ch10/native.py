"""Let the API enforce the shape, then run our own fact checks anyway.

Usage: python native.py "message text"
Environment: OPENAI_API_KEY, MODEL, OPENAI_BASE_URL (optional)
"""
import os
import sys
from datetime import date

import openai
from pydantic import ValidationError

from extractor import PROMPT
from schema import ReturnRequest, fact_problems


def extract_native(client: openai.OpenAI, model: str, message: str,
                   received_on: date) -> tuple[ReturnRequest | None, list[str]]:
    try:
        completion = client.chat.completions.parse(
            model=model,
            messages=[
                {"role": "system", "content": PROMPT.read_text(encoding="utf-8")},
                {"role": "user", "content": f"Message:\n{message}"},
            ],
            response_format=ReturnRequest,
            max_completion_tokens=2000,
        )
    except openai.LengthFinishReasonError:
        return None, ["reply was cut off"]
    except openai.ContentFilterFinishReasonError:
        return None, ["reply was filtered"]
    except ValidationError:
        return None, ["the server did not enforce the schema"]
    answer = completion.choices[0].message
    if answer.refusal:
        return None, ["model refused"]
    if answer.parsed is None:
        return None, ["empty reply"]
    found = fact_problems(answer.parsed, message, received_on)
    return (None if found else answer.parsed), found


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit('Usage: python native.py "message text"')
    record, problems = extract_native(openai.OpenAI(timeout=30), os.environ["MODEL"],
                                      sys.argv[1], date.today())
    print(record.model_dump_json(indent=2) if record else f"REJECTED {problems}")
