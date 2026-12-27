"""Remember exactly which tool definitions a person has read and approved."""

import hashlib
import json
from pathlib import Path

from mcp.types import Tool

PINS = Path("approved_tools.json")


def fingerprint(tool: Tool) -> str:
    """Everything the model will read about this tool, as one hash."""
    shown = [tool.name, tool.description, tool.input_schema]
    return hashlib.sha256(json.dumps(shown, sort_keys=True).encode()).hexdigest()


def approve(server: str, tools: list[Tool], path: Path = PINS) -> None:
    pins = json.loads(path.read_text()) if path.exists() else {}
    pins[server] = {tool.name: fingerprint(tool) for tool in tools}
    path.write_text(json.dumps(pins, indent=2, sort_keys=True))


def approved(server: str, tools: list[Tool], path: Path = PINS) -> list[Tool]:
    """Only the tools that are still word for word what was approved."""
    pins = json.loads(path.read_text()) if path.exists() else {}
    known = pins.get(server, {})
    return [tool for tool in tools if known.get(tool.name) == fingerprint(tool)]
