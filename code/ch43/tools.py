"""What the model may ask for. Two tools, both only read."""

import json
from pathlib import Path

from orders_api import ApiProblem, OrdersApi

POLICIES = json.loads(Path(__file__).with_name("policies.json").read_text("utf-8"))
TOPICS = POLICIES["topics"]


def tool(name: str, description: str, field: str, shape: dict) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "strict": True,
            "parameters": {
                "type": "object",
                "properties": {field: shape},
                "required": [field],
                "additionalProperties": False,
            },
        },
    }


DEFINITIONS = [
    tool(
        "get_order",
        "Item, total in taka, status and promised delivery date of one order of the "
        "signed-in customer. Needs the order number from the customer.",
        "number",
        {"type": "string", "description": "For example SD-50101"},
    ),
    tool(
        "read_policy",
        "The shop's rule on one topic. Use it before you say anything about a rule, a "
        "fee or a number of days. payment also covers calls that ask for a PIN or OTP.",
        "topic",
        {"type": "string", "enum": list(TOPICS)},
    ),
]


class Tools:
    """For one signed-in customer. The model never says who the customer is."""

    def __init__(self, api: OrdersApi, customer: str):
        self.api, self.customer = api, customer

    def run(self, name: str, arguments: str) -> dict:
        """Always gives a result. An error is also something the model has to read."""
        try:
            values = json.loads(arguments)
            if name == "get_order":
                return self.api.order(
                    self.customer, str(values["number"]).strip().upper()
                )
            if name == "read_policy":
                return {"rule": TOPICS[values["topic"]]}
            return {"error": f"There is no tool {name}."}
        except ApiProblem as problem:
            return {"error": problem.for_model, "kind": problem.kind}
        except (ValueError, KeyError, TypeError):
            return {"error": "Wrong arguments. Look at the description of the tool."}
