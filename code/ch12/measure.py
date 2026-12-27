"""Measure input tokens of one long chat under three memory rules. No model is called.

Usage: PYTHONPATH=../ch06 python measure.py
Counts are estimates: real chat formats add a few tokens per message.
"""
from types import SimpleNamespace

import tiktoken

from history import as_text, last_turns
from memory import SUMMARISE, Memory, compact

TURNS = 40
SYSTEM = "You are the support assistant of an online shop. Answer from tool results only."
# A stand-in of realistic length; a real summary comes from a model
SUMMARY = ("The customer asked about order SD-10233, a blender that is on the way and "
           "expected on 28 December. They also asked how returns work and were told that a "
           "request must be made within 7 days of delivery. They want a refund, not an "
           "exchange, if the item arrives damaged. No refund was promised. Still open: the "
           "customer will write again after delivery.")
encoding = tiktoken.get_encoding("o200k_base")


def tokens(messages: list[dict]) -> int:
    return len(encoding.encode(as_text(messages))) + 4 * len(messages)


def turn(number: int) -> list[dict]:
    """One scripted turn; every third turn uses a tool."""
    if number % 3 == 0:
        call = f"call_{number}"
        return [
            {"role": "user", "content": "SD-10233 এখন কোথায় আছে, একটু দেখে বলবেন?"},
            {"role": "assistant", "tool_calls": [{"id": call, "type": "function", "function": {
                "name": "get_order_status", "arguments": '{"order_id": "SD-10233"}'}}]},
            {"role": "tool", "tool_call_id": call, "content":
                '{"order_id": "SD-10233", "item": "blender", "status": "on_the_way", '
                '"expected_on": "2026-12-28"}'},
            {"role": "assistant", "content": "আপনার ব্লেন্ডারটি পথে আছে। পৌঁছানোর সম্ভাব্য "
                                             "তারিখ ২৮ ডিসেম্বর।"}]
    if number % 3 == 1:
        return [{"role": "user", "content": "How do I return it if it arrives broken?"},
                {"role": "assistant", "content": "Send a return request within 7 days of "
                 "delivery with a photo. The team checks it and tells you the decision."}]
    return [{"role": "user", "content": "taka ferot pete koto din lage?"},
            {"role": "assistant", "content": "Request approve howar por sadharonoto 7 theke 10 "
                                             "kormo dibosh lage."}]


class CountingSummariser:
    """Returns the stand-in summary and counts what the call would cost."""

    def __init__(self):
        self.used = 0

    def ask(self, question, system=None):
        self.used += tokens([{"role": "system", "content": system},
                             {"role": "user", "content": question}])
        return SimpleNamespace(usable=True, text=SUMMARY)


def main() -> None:
    full: list[dict] = []
    memory, summariser = Memory(), CountingSummariser()
    totals = {"full": 0, "window": 0, "summary": 0}
    system = [{"role": "system", "content": SYSTEM}]
    print(f"{'turn':>4} {'full':>7} {'window':>7} {'summary':>8}")
    for number in range(1, TURNS + 1):
        new = turn(number)
        full += new
        memory.messages += new
        # Size of the last call of this turn: everything except the final answer
        sizes = {
            "full": tokens(system + full[:-1]),
            "window": tokens(system + last_turns(full, 4)[:-1]),
            "summary": tokens(memory.prompt(SYSTEM)[:-1]),
        }
        for name, size in sizes.items():
            totals[name] += size
        if number in (1, 5, 10, 11, 20, 30, 40):
            print(f"{number:>4} {sizes['full']:>7} {sizes['window']:>7} {sizes['summary']:>8}")
        compact(summariser, memory)
    totals["summary"] += summariser.used
    print(f"{'sum':>4} {totals['full']:>7} {totals['window']:>7} {totals['summary']:>8}"
          f"   (summary includes {summariser.used} for its own calls)")


if __name__ == "__main__":
    main()
