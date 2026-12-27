"""An agent: tool calling in a loop, where the model picks every next step.

Usage: python agent.py "Which hub failed most on 2026-12-20?"
Environment: OPENAI_API_KEY, MODEL, OPENAI_BASE_URL (optional)
"""
import os
import sys
import time
from dataclasses import dataclass, field

import openai

from courier import DAYS, open_courier
from llm_client import LLMError, classify
from tools import definitions, run_tool

SYSTEM = f"""You answer questions from the operations team of a courier company.
Use the tools to look things up. Answer only from tool results; never guess.
If the tools cannot answer the question, say so plainly.
Data covers {DAYS[0]} to {DAYS[-1]}. Today is {DAYS[-1]}.
Answer in the language of the question, in at most three sentences."""
MAX_STEPS = 6          # model calls in one run
MAX_TOKENS = 30_000    # input and output together
MAX_SECONDS = 60


@dataclass
class Run:
    text: str = ""
    stopped_by: str = ""  # answered, steps, tokens, seconds or a finish_reason
    steps: int = 0
    tokens: int = 0
    seconds: float = 0.0
    calls: list[str] = field(default_factory=list)


def run_agent(client: openai.OpenAI, model: str, db, question: str, system: str = SYSTEM,
              max_steps: int = MAX_STEPS, max_seconds: float = MAX_SECONDS) -> Run:
    messages = [{"role": "system", "content": system}, {"role": "user", "content": question}]
    run, started = Run(stopped_by="steps"), time.monotonic()
    while run.steps < max_steps:
        try:
            response = client.chat.completions.create(
                model=model, messages=messages, tools=definitions(), max_completion_tokens=2000)
        except openai.APIError as error:
            raise LLMError(classify(error), "model call failed") from error
        run.steps += 1
        run.tokens += response.usage.total_tokens if response.usage else 0
        run.seconds = time.monotonic() - started
        choice = response.choices[0]
        if choice.finish_reason not in ("stop", "tool_calls"):
            run.stopped_by = choice.finish_reason
            break
        calls = choice.message.tool_calls or []
        if not calls:  # plain text: the natural end
            run.text = (choice.message.content or "").strip()
            run.stopped_by = "answered" if run.text else "empty"
            break
        if run.tokens > MAX_TOKENS or run.seconds > max_seconds:
            run.stopped_by = "tokens" if run.tokens > MAX_TOKENS else "seconds"
            break
        messages.append(choice.message.model_dump(exclude_none=True))
        for call in calls:
            name, arguments = call.function.name, call.function.arguments
            run.calls.append(f"{name}{arguments}")
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": run_tool(db, name, arguments)})
    return run


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    client = openai.OpenAI(timeout=600)
    run = run_agent(client, os.environ["MODEL"], open_courier()[0], argv[1], max_seconds=600)
    for call in run.calls:
        print("  tool:", call)
    print(f"{run.stopped_by} after {run.steps} steps, {run.tokens} tokens: {run.text}")
    return 0 if run.stopped_by == "answered" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
