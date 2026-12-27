"""Everything the model may ask for, and the rules that decide what really runs."""
import json
import logging
from collections.abc import Callable
from dataclasses import dataclass, field

import openai
from pydantic import BaseModel, ConfigDict, Field, ValidationError

import shop

log = logging.getLogger("toolbox")


class NoArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")


class OrderArguments(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order_id: str = Field(pattern=r"^SD-[0-9]{5}$",
                          description="Order id written by the customer, for example SD-10233")


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    arguments: type[BaseModel]
    run: Callable
    writes: bool = False


def _status(db, customer_id, args):
    return shop.get_order(db, customer_id, args.order_id) or {"error": "order not found"}


TOOLS = {tool.name: tool for tool in [
    Tool("list_my_orders",
         "List the signed-in customer's latest orders with their status. Use when the "
         "customer asks about an order but gives no order id.",
         NoArguments, lambda db, customer_id, args: {"orders": shop.list_orders(db, customer_id)}),
    Tool("get_order_status",
         "Get the status and expected delivery date of one order. Use for questions such "
         "as 'where is my parcel' when the order id is known.",
         OrderArguments, _status),
    Tool("cancel_order",
         "Ask to cancel one order. Use only when the customer clearly asks to cancel. "
         "The customer must confirm on screen before anything is cancelled.",
         OrderArguments, lambda db, customer_id, args:
             shop.cancel_order(db, customer_id, args.order_id), writes=True),
]}


def definitions() -> list[dict]:
    """Tool definitions in the Chat Completions format, with strict schemas."""
    return [openai.pydantic_function_tool(tool.arguments, name=tool.name,
                                          description=tool.description)
            for tool in TOOLS.values()]


@dataclass
class Toolbox:
    """Tools for one signed-in customer. The model never supplies customer_id."""
    db: object
    customer_id: str
    pending: list[tuple[str, BaseModel]] = field(default_factory=list)

    def run(self, name: str, arguments: str) -> dict:
        """Run one request from the model. Always return a result, never raise."""
        tool = TOOLS.get(name)
        if tool is None:
            return {"error": "unknown tool"}
        try:
            args = tool.arguments.model_validate_json(arguments or "{}")
        except ValidationError as err:
            return {"error": "bad arguments", "details": [
                f"{'.'.join(map(str, e['loc'])) or 'arguments'}: {e['msg']}"
                for e in err.errors()]}
        if tool.writes:
            if (name, args) not in self.pending:
                self.pending.append((name, args))
            return {"status": "waiting for the customer to confirm on screen"}
        return self._execute(tool, args)

    def confirm(self, index: int) -> dict:
        """Called by the application when the customer presses the Confirm button."""
        name, args = self.pending.pop(index)
        return self._execute(TOOLS[name], args)

    def _execute(self, tool: Tool, args: BaseModel) -> dict:
        try:
            result = tool.run(self.db, self.customer_id, args)
        except Exception:
            log.exception("tool failed name=%s", tool.name)
            return {"error": "the tool failed, do not guess the answer"}
        log.info("tool=%s customer=%s ok=%s", tool.name, self.customer_id,
                 "error" not in result)
        return result


def to_text(result: dict) -> str:
    return json.dumps(result, ensure_ascii=False)
