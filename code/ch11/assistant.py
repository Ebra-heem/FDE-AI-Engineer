"""The tool-calling loop with Chat Completions.

Usage: PYTHONPATH=../ch06 python assistant.py C-1 "Where is SD-10233?"
Environment: OPENAI_API_KEY, MODEL, OPENAI_BASE_URL (optional), REASONING_EFFORT (optional)
"""
import logging
import os
import sys
import time
from dataclasses import dataclass

import openai

from llm_client import LLMError, classify
from shop import open_shop
from toolbox import Toolbox, definitions, to_text

SYSTEM = """You are the order assistant of Sodaghor, an online shop.
Answer from tool results only. If a tool returns an error, say so plainly.
Never say that an order is cancelled before a tool result says "cancelled".
Reply in the language and script of the customer, in at most three sentences."""
SORRY = "Sorry, I could not finish this. A colleague will help you."
MAX_ROUNDS = 4       # model calls for one question
MAX_TOOL_CALLS = 6   # tool runs for one question
MAX_SECONDS = 60


@dataclass(frozen=True)
class Answer:
    text: str
    stopped_by: str  # "done" or the reason why the loop gave up


def ask(client: openai.OpenAI, model: str, toolbox: Toolbox, messages: list[dict],
        **options) -> Answer:
    """Answer the last user message. `messages` grows with every step."""
    used, deadline = 0, time.monotonic() + MAX_SECONDS
    for _ in range(MAX_ROUNDS):
        if time.monotonic() > deadline:
            return Answer(SORRY, "deadline")
        try:
            response = client.chat.completions.create(
                model=model, messages=messages, tools=definitions(),
                max_completion_tokens=2000, **options)
        except openai.APIError as err:
            raise LLMError(classify(err), "model call failed") from err
        choice = response.choices[0]
        if choice.finish_reason not in ("stop", "tool_calls"):
            return Answer(SORRY, choice.finish_reason)  # arguments may be cut in half
        calls = choice.message.tool_calls or []
        # Keep the request itself: each tool result must follow it
        messages.append(choice.message.model_dump(exclude_none=True))
        if not calls:
            text = (choice.message.content or "").strip()
            return Answer(text, "done") if text else Answer(SORRY, "empty")
        for call in calls:
            used += 1
            if used > MAX_TOOL_CALLS:
                result = {"error": "tool limit reached"}
            elif call.type != "function":
                result = {"error": "unknown tool"}
            else:
                result = toolbox.run(call.function.name, call.function.arguments)
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": to_text(result)})
    return Answer(SORRY, "too many rounds")


def show(messages: list[dict]) -> None:
    """Print what happened between the question and the answer."""
    for message in messages:
        for call in message.get("tool_calls", []):
            print(f"  model asks : {call['function']['name']} {call['function']['arguments']}"
                  f"  [{call['id']}]")
        if message["role"] == "tool":
            print(f"  code says  : {message['content']}  [{message['tool_call_id']}]")


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print('Usage: python assistant.py <customer_id> "question"', file=sys.stderr)
        return 2
    logging.basicConfig(level=logging.WARNING)
    # In a real application the customer id comes from the login session
    toolbox = Toolbox(open_shop(), argv[1])
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": argv[2]}]
    effort = os.environ.get("REASONING_EFFORT")
    options = {"reasoning_effort": effort} if effort else {}
    try:
        answer = ask(openai.OpenAI(timeout=30), os.environ["MODEL"], toolbox, messages, **options)
    except LLMError as err:
        print(f"Failed: {err.kind}", file=sys.stderr)
        return 1
    show(messages)
    print(f"Answer ({answer.stopped_by}): {answer.text}")
    for name, args in toolbox.pending:
        print(f"[Confirm button] {name} {args.model_dump()}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
