"""Ask several questions at the same time, with a limit on parallel calls."""
import asyncio
import os
import time

from openai import AsyncOpenAI

PARALLEL = 3


async def ask(client: AsyncOpenAI, gate: asyncio.Semaphore, question: str) -> str:
    async with gate:  # at most PARALLEL calls are inside this block
        response = await client.chat.completions.create(
            model=os.environ["MODEL"],
            messages=[{"role": "user", "content": question}],
            max_completion_tokens=2000,
        )
    return response.choices[0].message.content or ""


async def main() -> None:
    questions = [f"Question {n}" for n in range(1, 7)]
    gate = asyncio.Semaphore(PARALLEL)
    started = time.monotonic()
    async with AsyncOpenAI(timeout=30, max_retries=2) as client:
        results = await asyncio.gather(
            *(ask(client, gate, q) for q in questions), return_exceptions=True)
    for question, result in zip(questions, results):
        failed = isinstance(result, Exception)
        print(question, "->", type(result).__name__ if failed else result)
    print(f"{len(questions)} calls in about {time.monotonic() - started:.0f} seconds")


if __name__ == "__main__":
    asyncio.run(main())
