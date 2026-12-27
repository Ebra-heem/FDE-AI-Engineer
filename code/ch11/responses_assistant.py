"""The same loop with the Responses API. The toolbox does not change.

Usage: python responses_assistant.py C-1 "Where is SD-10233?"
"""
import os
import sys
import time

import openai

from assistant import MAX_ROUNDS, MAX_SECONDS, MAX_TOOL_CALLS, SORRY, SYSTEM, Answer
from llm_client import LLMError, classify
from shop import open_shop
from toolbox import Toolbox, definitions, to_text


def ask(client: openai.OpenAI, model: str, toolbox: Toolbox, items: list) -> Answer:
    # Responses puts the function fields directly on the tool
    tools = [{"type": "function", **tool["function"]} for tool in definitions()]
    used, deadline = 0, time.monotonic() + MAX_SECONDS
    for _ in range(MAX_ROUNDS):
        if time.monotonic() > deadline:
            return Answer(SORRY, "deadline")
        try:
            response = client.responses.create(
                model=model, instructions=SYSTEM, input=items, tools=tools,
                max_output_tokens=2000, store=False,
                include=["reasoning.encrypted_content"])
        except openai.APIError as err:
            raise LLMError(classify(err), "model call failed") from err
        if response.status != "completed":
            return Answer(SORRY, response.status)
        items += response.output  # reasoning items must travel with the calls
        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:
            text = response.output_text.strip()
            return Answer(text, "done") if text else Answer(SORRY, "empty")
        for call in calls:
            used += 1
            result = ({"error": "tool limit reached"} if used > MAX_TOOL_CALLS
                      else toolbox.run(call.name, call.arguments))
            items.append({"type": "function_call_output", "call_id": call.call_id,
                          "output": to_text(result)})
    return Answer(SORRY, "too many rounds")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit('Usage: python responses_assistant.py <customer_id> "question"')
    answer = ask(openai.OpenAI(timeout=30), os.environ["MODEL"],
                 Toolbox(open_shop(), sys.argv[1]), [{"role": "user", "content": sys.argv[2]}])
    print(f"Answer ({answer.stopped_by}): {answer.text}")
