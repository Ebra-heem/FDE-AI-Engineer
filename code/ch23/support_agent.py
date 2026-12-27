"""A support agent that reads orders from the customer's API.

python support_agent.py C-1001 "SD-50101 কোথায়?"
"""

import json
import logging
import os
import sys

import openai

from orders_api import ApiProblem, OrdersApi

log = logging.getLogger("support_agent")
SYSTEM = (
    "You answer customers of the online shop Sodaghor about their orders. Look every"
    " order up with get_order. Never guess a status or a date. Answer in one to three"
    " short sentences, in the language of the question."
)
GET_ORDER = {
    "type": "function",
    "function": {
        "name": "get_order",
        "description": "Item, total in taka, status and promised delivery date of one"
        " order of the customer who is signed in.",
        "parameters": {
            "type": "object",
            "properties": {
                "number": {"type": "string", "description": "For example SD-50101"}
            },
            "required": ["number"],
            "additionalProperties": False,
        },
    },
}


def get_order(api: OrdersApi, customer: str, arguments: str) -> str:
    """The model chooses the order number. The customer comes from our own login."""
    try:
        number = json.loads(arguments)["number"]
        return json.dumps(api.order(customer, str(number)), ensure_ascii=False)
    except ApiProblem as problem:
        log.warning("get_order failed kind=%s", problem.kind)
        return json.dumps({"error": problem.for_model})
    except (ValueError, KeyError, TypeError):
        return json.dumps({"error": "Send one argument called number."})


def answer(client, model: str, lookup, question: str, max_steps: int = 5) -> dict:
    """`lookup` takes the arguments the model wrote and returns text for the model."""
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": question},
    ]
    tokens, calls = 0, []
    for _ in range(max_steps):
        response = client.chat.completions.create(
            model=model, messages=messages, tools=[GET_ORDER], temperature=0
        )
        tokens += response.usage.total_tokens
        message = response.choices[0].message
        if not message.tool_calls:
            text = (message.content or "").strip()
            return {"text": text, "tokens": tokens, "calls": calls}
        messages.append(message.model_dump(exclude_none=True))
        for call in message.tool_calls:
            known = call.function.name == "get_order"
            result = lookup(call.function.arguments) if known else "unknown tool"
            calls.append(call.function.arguments)
            messages.append(
                {"role": "tool", "tool_call_id": call.id, "content": result}
            )
    return {"text": "", "tokens": tokens, "calls": calls}


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    logging.getLogger("orders_api").setLevel(logging.INFO)
    customer, question = sys.argv[1:]
    api = OrdersApi.from_env()
    found = answer(
        openai.OpenAI(),
        os.environ["MODEL"],
        lambda arguments: get_order(api, customer, arguments),
        question,
    )
    print(found["text"] or "We could not finish this. A colleague will answer you.")
