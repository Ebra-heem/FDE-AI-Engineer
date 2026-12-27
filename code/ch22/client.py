"""A small MCP client: list what a server offers, or call one tool.

python client.py list
python client.py call leave_balance '{}'
Set MCP_URL and MCP_TOKEN to use HTTP instead of starting the server here.
"""

import asyncio
import json
import os
import sys

import httpx2
from mcp import Client, MCPError, StdioServerParameters
from mcp.client.streamable_http import streamable_http_client
from mcp.types import TextContent


def local(script: str, **env: str) -> StdioServerParameters:
    """Start a server as a child process. It does not inherit your secrets."""
    return StdioServerParameters(command=sys.executable, args=[script], env=env)


def remote(url: str, token: str):
    headers = {"Authorization": f"Bearer {token}"}
    http = httpx2.AsyncClient(headers=headers, timeout=20)
    return streamable_http_client(url, http_client=http)


def connect() -> Client:
    if url := os.environ.get("MCP_URL"):
        return Client(remote(url, os.environ["MCP_TOKEN"]))
    return Client(
        local("leave_server.py", EMPLOYEE_ID=os.environ.get("EMPLOYEE_ID", "2207"))
    )


def text_of(result) -> str:
    return "\n".join(b.text for b in result.content if isinstance(b, TextContent))


async def main(action: str, *rest: str) -> None:
    async with connect() as client:
        print("protocol", client.protocol_version, "server", client.server_info.name)
        if action == "list":
            for tool in (await client.list_tools()).tools:
                print("tool    ", tool.name, list(tool.input_schema["properties"]))
            for item in (await client.list_resources()).resources:
                print("resource", item.uri)
            for item in (await client.list_resource_templates()).resource_templates:
                print("template", item.uri_template)
            for item in (await client.list_prompts()).prompts:
                print("prompt  ", item.name, [a.name for a in item.arguments or []])
        elif action == "read":
            for part in (await client.read_resource(rest[0])).contents:
                print(part.text)
        else:
            result = await client.call_tool(rest[0], json.loads(rest[1]))
            print("is_error", result.is_error)
            print(text_of(result))


if __name__ == "__main__":
    try:
        asyncio.run(main(*sys.argv[1:]))
    except* MCPError as group:
        problem = group
        while isinstance(problem, BaseExceptionGroup):
            problem = problem.exceptions[0]
        sys.exit(f"the server refused: {problem}")
