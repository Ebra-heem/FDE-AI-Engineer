"""One call to the model, with the token counts that the bill is made from."""

import os
from dataclasses import dataclass

import openai


class NotSent(Exception):
    """The provider refused the request. Nothing was billed."""


class Unknown(Exception):
    """Timeout or broken connection. The provider may still bill the call."""


@dataclass(frozen=True)
class Reply:
    text: str
    input: int
    output: int
    cached: int = 0
    written: int = 0


def chat(name: str, system: str, user: str, max_output: int, schema=None) -> Reply:
    """`name` is small or large; SMALL_MODEL and LARGE_MODEL say what that means."""
    extra = {}
    if schema:
        extra["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": "reply", "strict": True, "schema": schema},
        }
    try:
        done = openai.OpenAI(timeout=60, max_retries=0).chat.completions.create(
            model=os.environ[f"{name.upper()}_MODEL"],
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            max_completion_tokens=max_output,
            **extra,
        )
    except (openai.APIConnectionError, openai.InternalServerError) as err:
        raise Unknown(str(err)) from err
    except openai.APIError as err:
        raise NotSent(str(err)) from err
    details = done.usage.prompt_tokens_details
    return Reply(
        text=done.choices[0].message.content or "",
        input=done.usage.prompt_tokens,
        output=done.usage.completion_tokens,
        cached=getattr(details, "cached_tokens", None) or 0,
        written=getattr(details, "cache_write_tokens", None) or 0,
    )
