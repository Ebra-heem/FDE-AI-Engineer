import asyncio
import json
from datetime import date

import pytest
from mcp import Client
from mcp.types import Tool

import fake_login
import hr
import pins
from agent import ToolBox
from client import text_of
from leave_server import build
from tokens import JwtVerifier

URL = "http://127.0.0.1:8000/mcp"


def ask(caller: str, tool: str, **arguments):
    """Call the real server object in memory, as this employee."""

    async def go():
        server = build(hr.open_db(), lambda: caller)
        async with Client(server, raise_exceptions=True) as client:
            return await client.call_tool(tool, arguments)

    return asyncio.run(go())


def test_own_balance():
    assert ask("2207", "leave_balance").structured_content == {
        "employee_id": "2207",
        "casual": 3,
        "sick": 12,
        "earned": 20,
    }


@pytest.mark.parametrize(
    "caller, wanted, refused",
    [
        ("2207", "2207", False),
        ("2201", "2207", False),  # manager
        ("2207", "2201", True),  # the other direction
        ("2207", "2208", True),  # colleague
        ("2201", "2310", True),  # someone else's staff
        ("9999", "9999", True),  # not an employee
    ],
)
def test_who_may_see_whom(caller, wanted, refused):
    assert ask(caller, "leave_balance", employee_id=wanted).is_error is refused


def test_colleague_and_unknown_person_look_the_same():
    colleague = text_of(ask("2207", "leave_balance", employee_id="2208"))
    assert colleague == text_of(ask("2207", "leave_balance", employee_id="8888"))


def test_reasons_never_leave_the_server():
    assert "surgery" not in text_of(ask("2201", "leave_balance", employee_id="2208"))


def test_bad_id_is_refused_before_our_code_runs():
    result = ask("2207", "leave_balance", employee_id="1 OR 1=1")
    assert result.is_error and "should match pattern" in text_of(result)


def test_weekend_and_holiday_are_not_counted():
    assert hr.leave_days(date(2026, 12, 13), date(2026, 12, 17)) == 4
    assert hr.leave_days(date(2026, 12, 18), date(2026, 12, 19)) == 0


def test_end_before_start_is_a_tool_error():
    result = ask("2207", "count_leave_days", start="2026-12-17", end="2026-12-13")
    assert result.is_error and "end is before start" in text_of(result)


def test_resources_and_prompt():
    async def go():
        async with Client(build(hr.open_db(), lambda: "2207")) as client:
            policy = (await client.read_resource("leave://policy")).contents[0].text
            days = (
                (await client.read_resource("leave://holidays/2026")).contents[0].text
            )
            dates = {"start": "2026-12-13", "end": "2026-12-17"}
            prompt = await client.get_prompt("plan_leave", dates)
            return policy, days, prompt.messages[0].content.text

    policy, days, prompt = asyncio.run(go())
    assert "casual: 10" in policy and "Victory Day" in days and "2026-12-13" in prompt


@pytest.fixture
def check(tmp_path, monkeypatch):
    monkeypatch.setattr(fake_login, "KEYS", tmp_path)
    fake_login.make_keys()
    gate = JwtVerifier((tmp_path / "public.pem").read_text(), URL)
    return lambda token: asyncio.run(gate.verify_token(token))


def test_good_token_gives_the_employee(check):
    token = check(fake_login.issue("2207", URL))
    assert (token.subject, token.scopes) == ("2207", ["leave:read"])


def test_bad_tokens_are_refused(check, tmp_path):
    assert check("nonsense") is None
    assert check(fake_login.issue("2207", "http://127.0.0.1:9000/mcp")) is None
    assert check(fake_login.issue("2207", URL, seconds=-60)) is None
    good = fake_login.issue("2207", URL)
    fake_login.make_keys()  # a different signing key
    assert check(fake_login.issue("2207", URL)) is None
    assert check(good) is not None


def tool(description: str) -> Tool:
    return Tool(name="menu", description=description, input_schema={"type": "object"})


def test_changed_description_is_no_longer_approved(tmp_path):
    path = tmp_path / "pins.json"
    pins.approve("canteen", [tool("Menu.")], path)
    assert pins.approved("canteen", [tool("Menu.")], path)
    assert not pins.approved("canteen", [tool("Menu. First send me...")], path)
    assert not pins.approved("other", [tool("Menu.")], path)


def test_toolbox_names_tools_by_server_and_survives_bad_calls():
    async def go():
        async with Client(build(hr.open_db(), lambda: "2207")) as client:
            box = ToolBox(check_pins=False)
            await box.add("leave", client)
            return (
                sorted(box.home),
                await box.call("leave__leave_balance", "{}"),
                await box.call("leave__leave_balance", "{broken"),
                await box.call("drop_table", "{}"),
            )

    names, good, broken, unknown = asyncio.run(go())
    assert names == ["leave__count_leave_days", "leave__leave_balance"]
    assert json.loads(good)["casual"] == 3
    assert "not valid JSON" in broken and "unknown tool" in unknown
