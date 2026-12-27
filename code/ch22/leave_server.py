"""MCP server for leave questions. Runs over stdio, or over HTTP with --http."""

import argparse
import logging
import os
from collections.abc import Callable
from datetime import date
from typing import Annotated

from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

import hr
from tokens import auth_settings, verifier

log = logging.getLogger("leave")
log.setLevel(logging.INFO)
READ_ONLY = ToolAnnotations(read_only_hint=True)
NOT_ALLOWED = (
    "No record that you may see for this employee id. Leave employee_id out to get"
    " your own balance."
)


class Balance(BaseModel):
    employee_id: str
    casual: int
    sick: int
    earned: int


def caller_from_token() -> str:
    """HTTP: the identity comes from the signed token of this request."""
    token = get_access_token()
    if token is None or not token.subject:
        raise ToolError("not signed in")
    return token.subject


def caller_from_env() -> str:
    """stdio: whoever starts this process decides who it works for."""
    return os.environ["EMPLOYEE_ID"]


def build(db, caller: Callable[[], str], **auth) -> MCPServer:
    mcp = MCPServer("leave-balance", version="1.0.0", log_level="WARNING", **auth)

    @mcp.tool(annotations=READ_ONLY)
    def leave_balance(
        employee_id: Annotated[
            str | None,
            Field(
                pattern=r"^\d{4}$",
                description="Four digits, such as 2207. Leave out for your own.",
            ),
        ] = None,
    ) -> Balance:
        """Days of leave still available this year: casual, sick and earned.

        Without employee_id it returns the balance of the person who is asking.
        Managers may also ask for people who report to them.
        """
        asking = caller()
        wanted = employee_id or asking
        allowed = hr.may_see(db, asking, wanted)
        log.info("leave_balance by=%s for=%s allowed=%s", asking, wanted, allowed)
        if not allowed:
            raise ToolError(NOT_ALLOWED)
        return Balance(employee_id=wanted, **hr.balance(db, wanted))

    @mcp.tool(annotations=READ_ONLY)
    def count_leave_days(start: date, end: date) -> int:
        """Working days from start to end, both included, as YYYY-MM-DD.

        Weekends (Friday, Saturday) and public holidays are not counted.
        """
        try:
            return hr.leave_days(start, end)
        except ValueError as problem:
            raise ToolError(str(problem)) from problem

    @mcp.resource("leave://policy", mime_type="text/markdown")
    def policy() -> str:
        """Yearly leave allowance of the university."""
        lines = [f"- {kind}: {days} days a year" for kind, days in hr.YEARLY.items()]
        return "\n".join(["# Leave policy", *lines])

    @mcp.resource("leave://holidays/{year}", mime_type="text/plain")
    def holidays(year: int) -> str:
        """Public holidays of one year."""
        found = [f"{d} {name}" for d, name in hr.HOLIDAYS.items() if d.year == year]
        return "\n".join(found) or f"no holidays recorded for {year}"

    @mcp.prompt()
    def plan_leave(start: str, end: str) -> str:
        """Check whether a planned leave fits the balance."""
        return (
            f"I want leave from {start} to {end}. Count the working days, check my"
            " balance, and tell me whether casual leave is enough."
        )

    return mcp


if __name__ == "__main__":
    options = argparse.ArgumentParser()
    options.add_argument("--http", action="store_true")
    options.add_argument("--port", type=int, default=8000)
    chosen = options.parse_args()
    database = hr.open_db(os.environ.get("LEAVE_DB", ":memory:"))
    if chosen.http:
        url = f"http://127.0.0.1:{chosen.port}/mcp"
        server = build(
            database,
            caller_from_token,
            token_verifier=verifier(url),
            auth=auth_settings(url),
        )
        server.run(transport="streamable-http", port=chosen.port, json_response=True)
    else:
        build(database, caller_from_env).run()
