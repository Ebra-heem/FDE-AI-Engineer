"""The only door to the outside. Cleans the text, calls the model, writes an audit line.

Environment: SERVICE_TOKEN_FILE, OPENAI_API_KEY_FILE, MODEL, optionally
OPENAI_BASE_URL, LOCAL_MODEL, LOCAL_BASE_URL, AUDIT_FILE
Run: uvicorn gateway:app --port 8000
"""

import hashlib
import hmac
import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

import openai
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

import names
from redact import scrub

log = logging.getLogger("gateway")
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
SYSTEM = """You are the help desk of the online shop Sawdaghar. Reply in the language
of the message, in one or two sentences.
Private data was replaced by these marks: {marks}. Copy a mark exactly when you need
it. Do not make new marks."""


class Message(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    login_name: str = Field("", max_length=200)
    app: str = Field(pattern=r"^[a-z_]{3,30}$")


def secret(name: str) -> str:
    """Docker puts a secret in a file. A file does not show up in `docker inspect`."""
    return Path(os.environ[f"{name}_FILE"]).read_text("utf-8").strip()


def check_token(authorization: Annotated[str, Header()] = "") -> None:
    expected = f"Bearer {secret('SERVICE_TOKEN')}"
    if not hmac.compare_digest(authorization.encode(), expected.encode()):
        raise HTTPException(401, "invalid service token")


def audit(message: Message, sent: str, removed: dict, result: str) -> None:
    """Proof for the security team: how much was removed, not what it was."""
    line = {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "app": message.app,
        "model": os.environ["MODEL"],
        "sent_sha": hashlib.sha256(sent.encode()).hexdigest()[:16],
        "sent_chars": len(sent),
        "removed": removed,
        "result": result,
    }
    with open(
        os.environ.get("AUDIT_FILE", "audit.jsonl"), "a", encoding="utf-8"
    ) as file:
        file.write(json.dumps(line) + "\n")


def ask_model(system: str, text: str) -> str:
    client = openai.OpenAI(
        api_key=secret("OPENAI_API_KEY"), timeout=30, max_retries=1
    )
    reply = client.chat.completions.create(
        model=os.environ["MODEL"],
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": text},
        ],
        max_completion_tokens=300,
        store=False,
    )
    return reply.choices[0].message.content or ""


@app.post("/v1/reply", dependencies=[Depends(check_token)])
def reply(message: Message) -> dict:
    known = [message.login_name]
    if os.environ.get("LOCAL_BASE_URL"):
        try:
            known += names.find(message.text)
        except (openai.OpenAIError, ValueError) as err:
            # Not cleaned means not sent. A help desk can wait, a leak cannot
            log.error("name finder failed: %s", type(err).__name__)
            audit(message, "", {}, "not_sent")
            raise HTTPException(503, "answer is not available now") from err
    clean = scrub(message.text, known)
    marks = ", ".join(clean.private) or "none"
    try:
        answer = ask_model(SYSTEM.format(marks=marks), clean.text)
    except openai.OpenAIError as err:
        audit(message, clean.text, clean.counts(), "failed")
        raise HTTPException(503, "answer is not available now") from err
    text, unknown = clean.restore(answer)
    audit(message, clean.text, clean.counts(), "unknown_mark" if unknown else "ok")
    if unknown:
        raise HTTPException(503, "answer is not available now")
    return {"text": text}
