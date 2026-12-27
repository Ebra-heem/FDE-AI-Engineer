"""Turn one message into a checked ReturnRequest, or a list of reasons why not."""
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from pydantic import ValidationError

from llm_client import LLMClient
from schema import ReturnRequest, fact_problems

PROMPT = Path(__file__).with_name("extract_prompt.txt")
FENCE = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.DOTALL)
MAX_ATTEMPTS = 2


@dataclass(frozen=True)
class Result:
    record: ReturnRequest | None
    problems: list[str]
    attempts: int


def strip_fence(text: str) -> str:
    """Remove one code fence around the whole reply, and outer white space."""
    text = text.strip()
    match = FENCE.match(text)
    return match[1] if match else text


def check(text: str, message: str,
          received_on: date) -> tuple[ReturnRequest | None, list[str]]:
    """Shape first, then facts. Return the record only when both are fine."""
    try:
        record = ReturnRequest.model_validate_json(strip_fence(text))
    except ValidationError as err:
        return None, [f"{'.'.join(map(str, e['loc'])) or 'reply'}: {e['msg']}"
                      for e in err.errors()]
    found = fact_problems(record, message, received_on)
    return (None if found else record), found


def extract(client: LLMClient, message: str, received_on: date) -> Result:
    """Ask, check, and ask once more with the exact errors."""
    messages = [
        {"role": "system", "content": PROMPT.read_text(encoding="utf-8")},
        {"role": "user", "content": f"Message:\n{message}"},
    ]
    found: list[str] = []
    for attempt in range(1, MAX_ATTEMPTS + 1):
        reply = client.chat(messages)
        if not reply.usable:
            return Result(None, [f"unusable reply: {reply.finish_reason}"], attempt)
        record, found = check(reply.text, message, received_on)
        if record:
            return Result(record, [], attempt)
        messages += [
            {"role": "assistant", "content": reply.text},
            {"role": "user", "content":
                "Your JSON was rejected:\n- " + "\n- ".join(found)
                + "\nReply with the corrected JSON object only."},
        ]
    return Result(None, found, MAX_ATTEMPTS)
