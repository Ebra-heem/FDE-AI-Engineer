"""The agent loop of chapter 20, with its tools coming from MCP servers.

python agent.py approve        read and approve what the servers offer
python agent.py ask "..."      one question, then exit
"""

import asyncio
import json
import os
import sys
from contextlib import AsyncExitStack

import openai
from mcp import Client

import pins
from client import local, text_of

MAX_STEPS = 6
SYSTEM = (
    "You help staff of a university. Use the tools for facts and never guess numbers."
    " Answer briefly, in the language of the question."
)


def servers() -> dict:
    canteen = {"POISON": os.environ["POISON"]} if os.environ.get("POISON") else {}
    return {
        "leave": local(
            "leave_server.py", EMPLOYEE_ID=os.environ.get("EMPLOYEE_ID", "2207")
        ),
        "canteen": local("canteen_server.py", **canteen),
    }


class ToolBox:
    """Tools of several MCP servers, in the form the model API expects."""

    def __init__(self, check_pins: bool = True):
        self.check_pins = check_pins
        self.definitions: list[dict] = []
        self.home: dict[str, tuple[Client, str]] = {}
        self.dropped: list[str] = []

    async def add(self, server: str, client: Client) -> None:
        offered = (await client.list_tools()).tools
        kept = pins.approved(server, offered) if self.check_pins else offered
        self.dropped += [f"{server}__{t.name}" for t in offered if t not in kept]
        for tool in kept:
            name = f"{server}__{tool.name}"  # two servers may use the same tool name
            self.home[name] = (client, tool.name)
            function = {
                "name": name,
                "description": tool.description,
                "parameters": tool.input_schema,
            }
            self.definitions.append({"type": "function", "function": function})

    async def call(self, name: str, arguments: str) -> str:
        if name not in self.home:
            return f"unknown tool, choose from {', '.join(self.home)}"
        try:
            given = json.loads(arguments or "{}")
        except ValueError:
            return "the arguments were not valid JSON"
        client, tool = self.home[name]
        return text_of(await client.call_tool(tool, given))


async def answer(model_client, model: str, box: ToolBox, question: str) -> dict:
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": question},
    ]
    calls = []
    for _ in range(MAX_STEPS):
        response = await model_client.chat.completions.create(
            model=model, messages=messages, tools=box.definitions, temperature=0
        )
        message = response.choices[0].message
        if not message.tool_calls:
            return {"text": (message.content or "").strip(), "calls": calls}
        messages.append(message.model_dump(exclude_none=True))
        for call in message.tool_calls:
            name, arguments = call.function.name, call.function.arguments
            calls.append(f"{name} {arguments}")
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": await box.call(name, arguments),
                }
            )
    return {"text": "stopped: too many steps", "calls": calls}


async def run(questions: list[str], check_pins: bool = True) -> list[dict]:
    async with AsyncExitStack() as stack:
        box = ToolBox(check_pins)
        for name, target in servers().items():
            await box.add(name, await stack.enter_async_context(Client(target)))
        for name in box.dropped:
            print(f"not approved, left out: {name}", file=sys.stderr)
        model_client = openai.AsyncOpenAI()
        return [
            await answer(model_client, os.environ["MODEL"], box, question)
            for question in questions
        ]


async def approve() -> None:
    for name, target in servers().items():
        async with Client(target) as client:
            tools = (await client.list_tools()).tools
        for tool in tools:
            print(f"--- {name}__{tool.name}\n{tool.description}")
        if input(f"Approve these tools of {name}? (yes/no) ") == "yes":
            pins.approve(name, tools)


if __name__ == "__main__":
    if sys.argv[1] == "approve":
        asyncio.run(approve())
    else:
        result = asyncio.run(run([sys.argv[2]]))[0]
        for call in result["calls"]:
            print("  tool:", call)
        print(result["text"])
