"""POST /draft for the support screen. Start: uvicorn service:app --port 8045

Environment, besides that of desk.py: DESK_TOKEN (24 characters or more), DAY_LIMIT,
LOG_FILE, OFF_FILE (while this file exists, no drafts are made)
"""

import hmac
import json
import os
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import openai
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

import desk

TOKEN = os.environ["DESK_TOKEN"]
if len(TOKEN) < 24:
    raise RuntimeError("DESK_TOKEN is too short")
DAY_LIMIT = int(os.environ.get("DAY_LIMIT", "1000"))
LOG = Path(os.environ.get("LOG_FILE", "drafts.jsonl"))
OFF = Path(os.environ.get("OFF_FILE", "OFF"))
DHAKA = timezone(timedelta(hours=6))
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
lock, used = threading.Lock(), {}


class Ask(BaseModel):
    question: str = Field(min_length=2, max_length=1000)


class Verdict(BaseModel):
    id: str = Field(pattern=r"^[0-9a-f]{32}$")
    did: str = Field(pattern="^(sent|edited|threw_away)$")


def caller(authorization: str = Header("")) -> None:
    if not hmac.compare_digest(authorization.encode(), f"Bearer {TOKEN}".encode()):
        raise HTTPException(401)


def write(**row) -> None:
    line = json.dumps({"at": datetime.now(DHAKA).isoformat(timespec="seconds")} | row)
    with lock, LOG.open("a", encoding="utf-8") as file:
        file.write(line + "\n")


def count_one() -> None:
    """One process only. With more processes, count in Redis (chapter 33)."""
    today = datetime.now(DHAKA).date()
    with lock:
        if used.get(today, 0) >= DAY_LIMIT:
            raise HTTPException(429, "The limit of today is reached. Reply by hand.")
        number = used.get(today, 0) + 1
        used.clear()
        used[today] = number


@app.get("/health")
def health() -> dict:
    return {"ok": True, "drafts": not OFF.exists()}


@app.post("/draft", dependencies=[Depends(caller)])
def make(ask: Ask) -> dict:
    if OFF.exists():
        raise HTTPException(503, "Drafts are switched off. Reply by hand.")
    count_one()
    number = uuid.uuid4().hex
    try:
        done = desk.draft(ask.question)
    except openai.OpenAIError as err:
        write(id=number, status="model_error", kind=type(err).__name__)
        raise HTTPException(503, "No draft now. Reply by hand.") from None
    # No question and no draft in the log: customers write phone numbers in them
    keep = {k: done[k] for k in ("status", "problems", "tokens", "calls", "ms")}
    write(id=number, tracking_down=any("error" in t for t in done["tracked"]), **keep)
    ok = done["status"] == "ok"
    cited = {i: t for i, t in done["sources"].items() if f"[{i}]" in done["draft"]}
    return {
        "id": number, "status": done["status"], "draft": done["draft"] if ok else None,
        "sources": cited if ok else {}, "tracking": done["tracked"],
    }  # fmt: skip


@app.post("/verdict", dependencies=[Depends(caller)])
def verdict(seen: Verdict) -> dict:
    write(id=seen.id, did=seen.did)
    return {"ok": True}
