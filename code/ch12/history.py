"""Cut a message list without breaking it. The system message is kept elsewhere."""
import json
from collections.abc import Callable


def turns(messages: list[dict]) -> list[list[dict]]:
    """Split into turns. A turn is one user message and everything until the next."""
    groups: list[list[dict]] = []
    for message in messages:
        if message["role"] == "user":
            groups.append([])
        if not groups:
            raise ValueError("history must start with a user message")
        groups[-1].append(message)
    return groups


def join(groups: list[list[dict]]) -> list[dict]:
    return [message for group in groups for message in group]


def last_turns(messages: list[dict], keep: int) -> list[dict]:
    """Sliding window measured in whole turns."""
    if keep < 1:
        raise ValueError("keep must be at least 1")
    return join(turns(messages)[-keep:])


def fit(messages: list[dict], budget: int, count: Callable[[list[dict]], int]) -> list[dict]:
    """Drop the oldest whole turns until the rest fits the token budget."""
    groups = turns(messages)
    while len(groups) > 1 and count(join(groups)) > budget:
        groups.pop(0)
    if count(join(groups)) > budget:
        raise ValueError("the last turn alone is over the budget")
    return join(groups)


def check_pairs(messages: list[dict]) -> None:
    """Raise when a tool result has no request, or a request has no result."""
    waiting: set[str] = set()
    for message in messages:
        if message["role"] == "tool":
            if message["tool_call_id"] not in waiting:
                raise ValueError(f"orphan tool result {message['tool_call_id']}")
            waiting.remove(message["tool_call_id"])
            continue
        if waiting:
            raise ValueError(f"missing tool results {sorted(waiting)}")
        waiting = {call["id"] for call in message.get("tool_calls", [])}
    if waiting:
        raise ValueError(f"missing tool results {sorted(waiting)}")


def as_text(messages: list[dict]) -> str:
    """Plain transcript for the summariser."""
    lines = []
    for message in messages:
        if message.get("content"):
            lines.append(f"{message['role']}: {message['content']}")
        for call in message.get("tool_calls", []):
            lines.append(f"assistant asked for {call['function']['name']} "
                         f"{json.dumps(call['function']['arguments'], ensure_ascii=False)}")
    return "\n".join(lines)
