"""Words from a model, with a deadline for every kind of waiting and a spare model."""

import asyncio
import logging
import os
import re
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass

import openai

from breaker import Breaker

log = logging.getLogger("talk")


@dataclass(frozen=True)
class Limits:
    first: float = 3.0  # seconds until the first word
    gap: float = 2.0  # seconds of silence between words
    total: float = 20.0  # seconds for the whole answer


class Failed(Exception):
    """No model could answer, or an answer broke off in the middle."""


async def words(client, model: str, messages: list, limits: Limits):
    """Yield text as it comes. TimeoutError when any of the three limits is passed."""
    now = asyncio.get_running_loop().time
    end = now() + limits.total
    until = min(now() + limits.first, end)
    stream = None
    try:
        async with asyncio.timeout_at(until):
            stream = await client.chat.completions.create(
                model=model, messages=messages, max_completion_tokens=400, stream=True
            )
        while True:
            async with asyncio.timeout_at(until):
                chunk = await anext(stream, None)
            if chunk is None:
                raise Failed("the stream ended without a finish reason")
            if not chunk.choices:
                continue
            choice = chunk.choices[0]
            if choice.delta.content:
                yield choice.delta.content
                until = min(now() + limits.gap, end)
            if choice.finish_reason == "stop":
                return
            if choice.finish_reason:
                raise Failed(f"finish reason: {choice.finish_reason}")
    finally:
        if stream:
            await stream.close()  # also when the visitor has closed the page


class Talk:
    def __init__(self, client=None, limits: Limits = Limits()):
        # One place decides about retries and deadlines, and it is this file
        self.client = client or openai.AsyncOpenAI(
            max_retries=0, timeout=limits.total
        )
        self.limits = limits
        self.main, self.spare = os.environ["MAIN_MODEL"], os.environ["SPARE_MODEL"]
        self.breaker = Breaker()

    async def answer(self, messages: list) -> AsyncIterator[str]:
        """Change the model only while the visitor has not seen a word."""
        started = time.monotonic()
        for model in (self.main, self.spare):
            main = model == self.main
            if main and not self.breaker.allows():
                continue
            first = None
            try:
                async for text in words(self.client, model, messages, self.limits):
                    if first is None:
                        first = time.monotonic() - started
                    yield text
            except (TimeoutError, openai.APIError, Failed) as err:
                if main:
                    self.breaker.bad()
                name = type(err).__name__
                log.warning("model=%s failed=%s first=%s", model, name, first)
                if first is not None:
                    raise Failed("the answer broke off") from err
                continue
            if main:
                self.breaker.good()
            total = time.monotonic() - started
            log.info("model=%s first=%.2f total=%.2f", model, first or total, total)
            return
        raise Failed("no model answered")


END = re.compile(r"(?<=[.!?।])\s+|\n+")


async def sentences(pieces: AsyncIterator[str]) -> AsyncIterator[str]:
    """Hold the words back until a sentence is complete, so that it can be checked."""
    waiting = ""
    async for piece in pieces:
        waiting += piece
        while found := END.search(waiting):
            yield waiting[: found.end()]
            waiting = waiting[found.end() :]
    if waiting.strip():
        yield waiting
