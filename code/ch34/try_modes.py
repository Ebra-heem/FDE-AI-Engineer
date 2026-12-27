"""Put each kind of bad day in the place of the main model. Needs slow_model.py."""

import asyncio
import os
import time

os.environ.setdefault("OPENAI_API_KEY", "x")
os.environ.setdefault("OPENAI_BASE_URL", "http://127.0.0.1:8100/v1")
os.environ["SPARE_MODEL"] = "good"


async def run(mode: str) -> None:
    from talk import Failed, Talk

    os.environ["MAIN_MODEL"] = mode
    started, first, count, end = time.monotonic(), None, 0, "complete"
    try:
        async for _ in Talk().answer([{"role": "user", "content": "How long?"}]):
            first = first or time.monotonic() - started
            count += 1
    except Failed as err:
        end = str(err)
    total = time.monotonic() - started
    print(f"{mode:8}{first or 0:>6.1f}{total:>7.1f}{count:>7}  {end}")


async def outage(people: int) -> None:
    from talk import Talk

    os.environ["MAIN_MODEL"] = "dead"
    talk = Talk()
    waits = []
    for _ in range(people):
        started = time.monotonic()
        async for _ in talk.answer([{"role": "user", "content": "How long?"}]):
            waits.append(time.monotonic() - started)
            break
    print("first word, one visitor after another:", [round(w, 1) for w in waits])


if __name__ == "__main__":
    print(f"{'main':8}{'first':>6}{'total':>7}{'words':>7}")
    for mode in ("good", "thinks", "dead", "down", "stalls", "drips"):
        asyncio.run(run(mode))
    asyncio.run(outage(6))
