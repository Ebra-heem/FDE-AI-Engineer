"""Milestone 5: the same answer over HTTP.

Environment: DATABASE_URL, PORTAL_SECRET_FILE, MODEL, OPENAI_*, EMBED_MODEL
Run: uvicorn campus.service:app --port 8000
"""

import json
import logging
import os
import time
import uuid
from typing import Annotated

import psycopg
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from .answer import answer
from .pg_store import connect, search
from .who import groups

log = logging.getLogger("campus")
logging.basicConfig(level=logging.INFO, format="%(message)s")
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
MESSAGES = {
    "not_found": "The documents do not say this.",
    "unsure": "I am not sure enough to answer. Please ask the office.",
}


class Question(BaseModel):
    text: str = Field(min_length=2, max_length=500)


@app.get("/readyz")
def ready() -> dict:
    try:
        with connect(os.environ["DATABASE_URL"]) as db:
            db.execute("SELECT 1 FROM pieces LIMIT 1")
    except psycopg.Error as err:
        raise HTTPException(503, type(err).__name__) from err
    return {"ok": True}


@app.post("/v1/questions")
def ask(question: Question, who: Annotated[list[str], Depends(groups)]) -> dict:
    rid, start = f"q-{uuid.uuid4().hex[:10]}", time.monotonic()
    try:
        with connect(os.environ["DATABASE_URL"]) as db:
            passages = search(db, question.text, who)
    except psycopg.Error as err:
        log.error(json.dumps({"rid": rid, "error": type(err).__name__}))
        raise HTTPException(503, "not available now") from err
    result = answer(question.text, passages)
    # No question and no answer in the log: people write private things here
    line = {"rid": rid, "status": result["status"]}
    line |= {"pieces": [p["id"] for p in passages]}
    log.info(json.dumps(line | {"ms": round(1000 * (time.monotonic() - start))}))
    if result["status"] == "failed":
        raise HTTPException(503, "not available now")
    text = result.get("answer") or MESSAGES[result["status"]]
    return {"text": text, "sources": result.get("sources", []), "reference": rid}
