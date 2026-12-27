"""The read-only tools the agent may ask for."""
import json
import logging
from typing import Callable, Literal

import openai
from pydantic import BaseModel, ConfigDict, Field, ValidationError

import courier

log = logging.getLogger("tools")
Hub = Literal["Dhaka", "Chattogram", "Sylhet", "Khulna"]


class Arguments(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Day(Arguments):
    day: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$", description="Date as YYYY-MM-DD")


class Failures(Day):
    hub: Hub | None = Field(description="One hub, or null for all hubs")


class Parcel(Arguments):
    parcel_id: str = Field(pattern=r"^DJ-\d{4}$", description="For example DJ-1042")


class Rider(Arguments):
    rider_id: str = Field(pattern=r"^R-\d$", description="For example R-2, found in a parcel")


NOTHING = {"error": "not found"}
TOOLS: dict[str, tuple[str, type[Arguments], Callable]] = {
    "count_parcels": ("Count delivered and failed parcels per hub on one day.", Day,
                      lambda db, a: courier.day_counts(db, a.day)),
    "list_failures": ("List the failed parcels of one day with the rider's note on why.", Failures,
                      lambda db, a: {"failures": courier.failures(db, a.day, a.hub)}),
    "get_parcel": ("Get day, hub, rider id, status, cash due and note of one parcel.", Parcel,
                   lambda db, a: courier.parcel(db, a.parcel_id) or NOTHING),
    "get_rider": ("Get the name and phone number of a rider.", Rider,
                  lambda db, a: courier.rider(db, a.rider_id) or NOTHING)}


def definitions() -> list[dict]:
    return [openai.pydantic_function_tool(arguments, name=name, description=description)
            for name, (description, arguments, _) in TOOLS.items()]


def run_tool(db, name: str, arguments: str) -> str:
    """Run one request. The model always gets a result, never an exception."""
    if name not in TOOLS:
        return json.dumps({"error": f"unknown tool, choose from {', '.join(TOOLS)}"})
    _, model, function = TOOLS[name]
    try:
        result = function(db, model.model_validate_json(arguments or "{}"))
    except ValidationError as error:
        result = {"error": "bad arguments", "details": [
            f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors()]}
    except Exception:
        log.exception("tool failed name=%s", name)
        result = {"error": "the tool failed, do not guess the answer"}
    return json.dumps(result, ensure_ascii=False)
