"""The IT desk assistant, small enough to practise operations on.

Environment: OPENAI_API_KEY, optionally OPENAI_BASE_URL, HOME_DIR (default: here)
Run: uvicorn app:app --port 8000
"""

import hashlib
import hmac
import json
import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Annotated

import openai
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

HOME = Path(os.environ.get("HOME_DIR", Path(__file__).parent))
app = FastAPI()


class Question(BaseModel):
    user: str = Field(min_length=1, max_length=100)
    text: str = Field(min_length=1, max_length=2000)


def check_token(authorization: Annotated[str, Header()] = "") -> None:
    """tokens.txt may hold two lines, so that a change of token needs no downtime."""
    given = authorization.removeprefix("Bearer ").encode()
    tokens = (HOME / "tokens.txt").read_text("utf-8").split()
    # A list, not a generator: always compare with every token
    if not any([hmac.compare_digest(given, token.encode()) for token in tokens]):
        raise HTTPException(401, "invalid token")


def version_for(user: str) -> str:
    """The same person always gets the same version while the share stays the same."""
    release = json.loads((HOME / "release.json").read_text("utf-8"))
    place = int(hashlib.sha256(user.encode()).hexdigest(), 16) % 100
    return release["next"] if place < release["share"] else release["stable"]


def search(text: str) -> list[str]:
    words = [w for w in re.findall(r"\w+", text) if len(w) > 2]
    match = " OR ".join(f'"{w}"' for w in words) or '"-"'
    # mode=ro: without it SQLite would quietly create an empty database
    with sqlite3.connect(f"file:{HOME / 'index.db'}?mode=ro", uri=True) as db:
        rows = db.execute(
            "SELECT text FROM passages WHERE passages MATCH ? ORDER BY rank LIMIT 3",
            (match,),
        )
        return [row[0] for row in rows]


def log(**line) -> None:
    with open(HOME / "log.jsonl", "a", encoding="utf-8") as file:
        file.write(json.dumps({"at": time.time()} | line) + "\n")


@app.get("/healthz")
def alive() -> dict:
    return {"ok": True}


@app.get("/readyz")
def ready() -> dict:
    """Can it do its job? Reads the database and the release, not the model."""
    try:
        search("password")
        version_for("health")
    except (sqlite3.Error, OSError, ValueError, KeyError) as err:
        raise HTTPException(503, type(err).__name__) from err
    return {"ok": True}


@app.post("/v1/answer", dependencies=[Depends(check_token)])
def answer(question: Question) -> dict:
    version, start = version_for(question.user), time.monotonic()
    result = "error"
    try:
        settings = json.loads(
            (HOME / "versions" / f"{version}.json").read_text("utf-8")
        )
        passages = search(question.text)
        reply = openai.OpenAI(timeout=30, max_retries=1).chat.completions.create(
            model=settings["model"],
            messages=[
                {"role": "system", "content": settings["prompt"]},
                {
                    "role": "user",
                    "content": "\n".join(passages) + f"\n\nQuestion: {question.text}",
                },
            ],
            max_completion_tokens=200,
        )
        result = "ok"
        return {"text": reply.choices[0].message.content, "version": version}
    except (openai.OpenAIError, sqlite3.Error, OSError, KeyError) as err:
        raise HTTPException(503, "answer is not available now") from err
    finally:
        ms = round(1000 * (time.monotonic() - start))
        log(version=version, result=result, ms=ms)
