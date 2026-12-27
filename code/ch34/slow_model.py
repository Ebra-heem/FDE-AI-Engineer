"""A stand-in for a model API that is slow in ways you can choose.

Run: uvicorn slow_model:app --port 8100
The model name decides:
  good     first word after 0.4 s, then a word every 0.05 s
  thinks   first word after 6 s
  stalls   five words, then nothing for 30 s
  drips    a word every 1.5 s, never a long silence
  dead     takes the request and never answers
  down     503 at once
It contains no model: replies are fixed text.
"""

import asyncio
import json

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

TEXT = (
    "Delivery outside Dhaka takes two to four days. It costs 120 taka up to one kg. "
    "Every extra kg costs 25 taka. For more help please call 09600-000333."
)
#        before the first word, between words, stop after this many words
MODES = {
    "good": (0.4, 0.05, None),
    "thinks": (6, 0.05, None),
    "stalls": (0.4, 0.05, 5),
    "drips": (1.5, 1.5, None),
}
app = FastAPI()


def chunk(text: str | None, finish: str | None = None) -> str:
    delta = {} if text is None else {"content": text}
    body = {
        "id": "mock",
        "object": "chat.completion.chunk",
        "created": 0,
        "model": "mock",
        "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
    }
    return f"data: {json.dumps(body)}\n\n"


@app.post("/v1/chat/completions")
async def complete(request: Request):
    body = await request.json()
    mode = body["model"]
    if mode == "down":
        return JSONResponse({"error": {"message": "overloaded"}}, 503)
    if mode == "dead":
        await asyncio.sleep(60)
    first, gap, stop = MODES[mode]
    words = [w + " " for w in TEXT.split()]

    async def stream():
        await asyncio.sleep(first)
        for number, word in enumerate(words):
            if number == stop:
                await asyncio.sleep(30)
            yield chunk(word)
            await asyncio.sleep(gap)
        yield chunk(None, "stop")
        yield "data: [DONE]\n\n"

    if body.get("stream"):
        return StreamingResponse(stream(), media_type="text/event-stream")
    await asyncio.sleep(first + gap * len(words))
    message = {"role": "assistant", "content": TEXT}
    choice = {"index": 0, "message": message, "finish_reason": "stop"}
    return {
        "id": "mock",
        "object": "chat.completion",
        "created": 0,
        "model": mode,
        "choices": [choice],
    }
