"""A small internal AI service that other applications can call.

Environment: SERVICE_TOKEN plus the variables of llm_client.py
Run: uvicorn service:app --port 8000
"""
import hmac
import os
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from llm_client import LLMClient, LLMError

SYSTEM = """You are a support assistant for an online shop.
Answer only questions about orders, delivery, returns and refunds.
If you are not given the facts, say that a colleague will check."""

app = FastAPI()


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class Answer(BaseModel):
    answer: str
    request_id: str | None


@lru_cache
def get_client() -> LLMClient:
    # Usual worst case: 2 attempts x 12 seconds, plus the wait between them
    return LLMClient(timeout=12, max_retries=1)


def check_token(authorization: Annotated[str, Header()] = "") -> None:
    expected = f"Bearer {os.environ['SERVICE_TOKEN']}"
    # compare_digest takes the same time for every wrong token
    if not hmac.compare_digest(authorization.encode(), expected.encode()):
        raise HTTPException(401, "invalid service token")


@app.post("/v1/answers", dependencies=[Depends(check_token)])
def create_answer(body: Question,
                  client: Annotated[LLMClient, Depends(get_client)]) -> Answer:
    try:
        reply = client.ask(body.question, system=SYSTEM)
    except LLMError as err:
        # The caller learns that it failed, not the provider's internal details
        raise HTTPException(503, "answer is not available now") from err
    if not reply.usable:
        raise HTTPException(503, "answer is not available now")
    return Answer(answer=reply.text, request_id=reply.request_id)
