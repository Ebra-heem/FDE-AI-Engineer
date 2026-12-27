"""Send an answer to the browser while it is being written.

Environment: SERVICE_TOKEN, OPENAI_API_KEY, MAIN_MODEL, SPARE_MODEL,
optionally OPENAI_BASE_URL
Run: uvicorn app:app --port 8000
"""

import hmac
import json
import logging
import os
import re
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from talk import Failed, Talk, sentences

logging.basicConfig(level=logging.INFO, format="%(name)s %(message)s")
logging.getLogger("httpx2").setLevel(logging.WARNING)

SYSTEM = """You are the help desk of the courier company Drutojan. Answer in the
language of the question, in two to four short sentences."""
OUR_PHONES = {"09600000333"}
SORRY = "This part of the answer was held back. Please call 09600-000333."
app = FastAPI()


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


@lru_cache
def get_talk() -> Talk:
    return Talk()


def check_token(authorization: Annotated[str, Header()] = "") -> None:
    expected = f"Bearer {os.environ['SERVICE_TOKEN']}"
    if not hmac.compare_digest(authorization.encode(), expected.encode()):
        raise HTTPException(401, "invalid service token")


def event(name: str, **data) -> str:
    """JSON keeps line breaks inside the text from breaking the event."""
    return f"event: {name}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def safe(sentence: str) -> bool:
    """Only our own phone number may leave. See chapter 31 for the full gate."""
    numbers = re.findall(r"\d(?:[\s-]?\d){7,}", sentence)
    return all(re.sub(r"\D", "", number) in OUR_PHONES for number in numbers)


async def events(talk: Talk, question: str):
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": question},
    ]
    try:
        async for sentence in sentences(talk.answer(messages)):
            if not safe(sentence):
                yield event("replace", text=SORRY)
                return
            yield event("text", text=sentence)
        yield event("done")
    except Failed:
        yield event("failed", text="The answer broke off. Please try again.")


@app.post("/v1/answers/stream", dependencies=[Depends(check_token)])
async def stream(body: Question, talk: Annotated[Talk, Depends(get_talk)]):
    return StreamingResponse(
        events(talk, body.question),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
