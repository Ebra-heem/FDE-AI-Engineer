"""The assistant over HTTP. Laravel calls it after its own login check.

Environment: SERVICE_TOKEN, REDIS_URL, MODEL, OPENAI_*, ORDERS_API_URL, ORDERS_API_TOKEN
Run: uvicorn service:app --port 8000
"""

import hmac
import json
import logging
import os
import time
import uuid
from functools import lru_cache
from typing import Annotated

import openai
import redis
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from assistant import new_client, turn
from orders_api import OrdersApi
from tools import Tools

log = logging.getLogger("support")
logging.basicConfig(level=logging.INFO, format="%(message)s")
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
KEEP_SECONDS = 30 * 60


class Message(BaseModel):
    customer: str = Field(pattern=r"^C-\d{4}$")  # from the login of Laravel
    chat: str = Field(pattern=r"^[0-9a-f-]{36}$")
    text: str = Field(min_length=1, max_length=1000)


def check_token(authorization: Annotated[str, Header()] = "") -> None:
    expected = f"Bearer {os.environ['SERVICE_TOKEN']}"
    if not hmac.compare_digest(authorization.encode(), expected.encode()):
        raise HTTPException(401, "invalid service token")


@lru_cache(maxsize=1)
def store() -> redis.Redis:
    return redis.Redis.from_url(os.environ["REDIS_URL"], decode_responses=True)


@app.post("/v1/messages", dependencies=[Depends(check_token)])
def message(body: Message) -> dict:
    # The customer is part of the key: another customer's chat id finds nothing
    key = f"chat:{body.customer}:{body.chat}"
    rid, start = f"m-{uuid.uuid4().hex[:10]}", time.monotonic()
    with store().lock(f"{key}:lock", timeout=90, blocking_timeout=1):
        history = json.loads(store().get(key) or "[]")
        try:
            done = turn(
                new_client(),
                Tools(OrdersApi.from_env(), body.customer),
                history,
                body.text,
            )
        except openai.OpenAIError as err:
            log.error(json.dumps({"rid": rid, "error": type(err).__name__}))
            raise HTTPException(503, "please call 09600-000000") from err
        store().set(
            key, json.dumps(done["history"], ensure_ascii=False), ex=KEEP_SECONDS
        )
    line = {
        "rid": rid, "end": done["end"], "problems": len(done["problems"]),
        "tools": [t["name"] for t in done["tools"]], "tokens": done["tokens"],
        "ms": round(1000 * (time.monotonic() - start)),
    }  # fmt: skip
    log.info(json.dumps(line))
    return {
        "text": done["text"],
        "reference": rid,
        "needs_person": done["end"] != "answered",
    }


@app.exception_handler(redis.exceptions.LockError)
def busy(request, err):
    return JSONResponse({"detail": "the last message is not answered yet"}, 409)
