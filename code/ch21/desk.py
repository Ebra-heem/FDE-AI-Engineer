"""The tools of the investigator, for one signed-in customer."""

import logging
import time
from typing import Literal

import openai
from pydantic import BaseModel, ConfigDict, Field, ValidationError

import support
from support import Courier, CourierDown

log = logging.getLogger("desk")


class Arguments(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Order(Arguments):
    order_id: str = Field(pattern=r"^SD-\d{5}$", description="For example SD-30101")


class Tracking(Arguments):
    tracking_id: str = Field(
        pattern=r"^TR-\d{3}$", description="For example TR-501, taken from get_order"
    )


class Policy(Arguments):
    topic: Literal["late_or_lost", "damaged", "changed_mind"] = Field(
        description=(
            "late_or_lost: it did not arrive. damaged: it arrived broken."
            " changed_mind: it arrived, but the customer does not want it."
        )
    )


class Refund(Order):
    reason: Literal["late", "lost", "damaged", "changed_mind"] = Field(
        description=(
            "late: not arrived, still on the way. lost: the courier says lost."
            " damaged: arrived broken. changed_mind: arrived, but not wanted."
        )
    )


TOOLS = {
    "get_order": (
        Order,
        "Get item, category, price, promised date and tracking id of one order.",
    ),
    "track_parcel": (
        Tracking,
        "Ask the courier where a parcel is, and when it was delivered.",
    ),
    "get_policy": (Policy, "Read the refund rule for one kind of problem."),
    "request_refund": (
        Refund,
        (
            "Ask for a refund. The shop checks the rule and a person approves."
            " Use only when the customer wants money back and the rule allows it."
        ),
    ),
}
DOWN = (
    "the courier system is not answering. Trying again now will not help. Tell the"
    " customer that the parcel cannot be checked at the moment and that a colleague"
    " will follow up."
)
TIMEOUT = (
    "the courier system did not answer in time. This is often temporary: try once"
    " more."
)


class Desk:
    """The last three options exist only to measure what each improvement is worth."""

    def __init__(
        self,
        db,
        customer_id: str,
        courier: Courier,
        tries: int = 2,
        clear_errors: bool = True,
        explain_choices: bool = True,
    ):
        self.db, self.customer_id, self.courier, self.tries = (
            db,
            customer_id,
            courier,
            tries,
        )
        self.clear_errors, self.explain_choices = clear_errors, explain_choices
        self.courier_failures = 0

    def definitions(self) -> list[dict]:
        tools = [
            openai.pydantic_function_tool(
                arguments, name=name, description=description
            )
            for name, (arguments, description) in TOOLS.items()
        ]
        if not self.explain_choices:
            for tool in tools:
                for field in ("topic", "reason"):
                    tool["function"]["parameters"]["properties"].get(field, {}).pop(
                        "description", 0
                    )
        return tools

    def _ask_courier(self, tracking_id: str) -> dict | None:
        """A short failure is repaired here, so the model never has to think about it."""
        for left in reversed(range(self.tries)):
            try:
                return self.courier.track(tracking_id)
            except CourierDown:
                if not left:
                    raise
                time.sleep(1)

    def run(self, name: str, arguments: str) -> dict:
        """Run one request. The answer is always a dict, also when something breaks.

        {"needs_approval": ...} means: allowed by the rules, but a person must say yes.
        """
        if name not in TOOLS:
            return {"error": f"unknown tool, choose from {', '.join(TOOLS)}"}
        try:
            args = TOOLS[name][0].model_validate_json(arguments or "{}")
        except ValidationError as error:
            return {
                "error": "bad arguments",
                "details": [
                    f"{'.'.join(map(str, e['loc']))}: {e['msg']}"
                    for e in error.errors()
                ],
            }
        try:
            return getattr(self, name)(args)
        except CourierDown:
            self.courier_failures += 1
            if not self.clear_errors:
                return {"error": "error"}
            first = self.tries == 1 and self.courier_failures == 1
            return {"error": TIMEOUT if first else DOWN}
        except Exception:
            log.exception("tool failed name=%s", name)
            return {"error": "internal problem, do not guess the answer"}

    def get_order(self, args: Order) -> dict:
        order = support.get_order(self.db, self.customer_id, args.order_id)
        if order is None:
            return {
                "error": (
                    "this customer has no such order. Ask the customer to check the"
                    " number."
                )
            }
        return {
            key: order[key]
            for key in (
                "order_id",
                "item",
                "category",
                "price",
                "promised_on",
                "tracking_id",
            )
        }

    def track_parcel(self, args: Tracking) -> dict:
        owned = self.db.execute(
            "SELECT 1 FROM orders WHERE tracking_id = ? AND customer_id = ?",
            (args.tracking_id, self.customer_id),
        ).fetchone()
        parcel = self._ask_courier(args.tracking_id) if owned else None
        return parcel or {
            "error": "no such parcel. Take the tracking id from get_order."
        }

    def get_policy(self, args: Policy) -> dict:
        return {"rule": support.POLICY[args.topic]}

    def request_refund(self, args: Refund) -> dict:
        order = support.get_order(self.db, self.customer_id, args.order_id)
        if order is None:
            return {"error": "this customer has no such order"}
        parcel = self._ask_courier(order["tracking_id"])
        try:
            amount = support.refund_amount(order, parcel, args.reason)
        except ValueError as rule:
            return {"error": f"refund not allowed: {rule}"}
        return {
            "needs_approval": {
                "order_id": args.order_id,
                "amount": amount,
                "reason": args.reason,
            }
        }
