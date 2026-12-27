"""One small function between our code and the model."""

import json
import os

import openai


class NoAnswer(Exception):
    """The model was down, too slow, or did not return what we asked for."""


def chat(system: str, user: str, schema: dict | None = None):
    """Return the text, or the parsed JSON when a schema is given."""
    extra = {}
    if schema:
        extra["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": "reply", "strict": True, "schema": schema},
        }
    try:
        reply = openai.OpenAI(timeout=60, max_retries=1).chat.completions.create(
            model=os.environ["MODEL"],
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            max_completion_tokens=600,
            **extra,
        )
        text = reply.choices[0].message.content or ""
        return json.loads(text) if schema else text.strip()
    except (openai.APIError, ValueError) as err:
        raise NoAnswer(str(err)) from err
