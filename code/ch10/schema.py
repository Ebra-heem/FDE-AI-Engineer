"""The shape of one return request, and the checks a shape cannot express."""
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

BANGLA_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


class ReturnRequest(BaseModel):
    # strict: "2" is not a number; forbid: an unknown key is an error
    model_config = ConfigDict(strict=True, extra="forbid")

    order_id: Annotated[str, Field(pattern=r"^SD-[0-9]{5}$")] | None
    product: Annotated[str, Field(min_length=1, max_length=100)] | None
    quantity: Annotated[int, Field(ge=1, le=100)] | None
    action: Literal["refund", "exchange", "repair"] | None
    reason: Literal["damaged", "wrong_item", "not_as_described", "changed_mind", "other"]
    delivered_on: date | None
    quote: Annotated[str, Field(min_length=1, max_length=200)]


def squash(text: str) -> str:
    """Make digits and white space comparable."""
    return " ".join(text.translate(BANGLA_DIGITS).split())


def fact_problems(record: ReturnRequest, message: str, received_on: date) -> list[str]:
    """Compare a well-formed record with the message it came from."""
    source, found = squash(message), []
    if record.order_id and record.order_id not in source:
        found.append("order_id is not in the message")
    if squash(record.quote) not in source:
        found.append("quote is not copied from the message")
    if record.delivered_on:
        if record.delivered_on > received_on:
            found.append("delivered_on is after the message was received")
        if str(record.delivered_on.year) not in source:
            found.append("delivered_on: the message has no full date, use null")
    return found
