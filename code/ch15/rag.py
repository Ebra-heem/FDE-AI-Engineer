"""Retrieve, augment, generate: answer a question from stored passages only."""
import hashlib
import json
import logging
import re
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from llm_client import LLMClient, LLMError
from store import Hit

trace_log = logging.getLogger("rag.trace")

NOT_FOUND = "NOT_IN_DOCUMENTS"
HERE = Path(__file__).parent
ANSWER_PROMPT = (HERE / "answer_prompt.txt").read_text(encoding="utf-8")
REWRITE_PROMPT = (HERE / "rewrite_prompt.txt").read_text(encoding="utf-8")
PROMPT_VERSION = hashlib.sha256((ANSWER_PROMPT + REWRITE_PROMPT).encode()).hexdigest()[:8]

BANGLA_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
NUMBER = re.compile(r"\d+(?:[.:,]\d+)*")
MAX_QUESTION = 1000
MAX_HISTORY = 4  # earlier messages shown to the rewriter

Search = Callable[[str], list[Hit]]


@dataclass(frozen=True)
class Answer:
    status: str  # answered, not_found, unsupported or failed
    text: str
    passages: list[Hit]
    trace_id: str


def numbers(text: str) -> set[str]:
    """Every number in the text, with Bangla and English digits treated alike."""
    return {n.replace(",", "") for n in NUMBER.findall(text.translate(BANGLA_DIGITS))}


def augment(question: str, hits: list[Hit]) -> str:
    """Put the passages and the question into one message. Plain string building."""
    # Escaping "<" stops a document from closing the tag and posing as our own text
    passages = "\n".join(f'<passage id="{hit.id}">{hit.body.replace("<", "&lt;")}</passage>'
                         for hit in hits)
    return f"<passages>\n{passages}\n</passages>\n\nQuestion: {question}"


def rewrite(client: LLMClient, question: str, history: list[dict]) -> str:
    """Turn a follow-up into a question that can be searched on its own."""
    if not history:
        return question
    talk = "\n".join(f"{m['role']}: {m['content']}" for m in history[-MAX_HISTORY:])
    reply = client.ask(f"Conversation:\n{talk}\n\nLast message: {question}", REWRITE_PROMPT)
    text = reply.text.strip()
    # A strange rewrite is worse than none: fall back to what the student typed
    return text if reply.usable and len(text) <= MAX_QUESTION else question


def judge(text: str, question: str, hits: list[Hit]) -> str:
    """Decide what the reply is, using code only."""
    if text.strip().strip(".") == NOT_FOUND:
        return "not_found"
    allowed = numbers(question).union(*(numbers(hit.body) for hit in hits))
    if NOT_FOUND in text or numbers(text) - allowed:
        return "unsupported"
    return "answered"


def answer(client: LLMClient, search: Search, question: str,
           history: list[dict] | None = None) -> Answer:
    question = question.strip()
    if not 0 < len(question) <= MAX_QUESTION:
        raise ValueError(f"question must have 1 to {MAX_QUESTION} characters")
    trace = {"trace_id": uuid.uuid4().hex[:12], "question": question, "query": question,
             "hits": [], "model": client.model, "prompt": PROMPT_VERSION}
    started, hits, text = time.monotonic(), [], ""
    try:
        trace["query"] = rewrite(client, question, history or [])
        hits = search(trace["query"])
        trace["hits"] = [[hit.id, round(hit.score, 3)] for hit in hits]
        if not hits:
            status = "not_found"  # nothing to read, so do not ask the model
        else:
            reply = client.ask(augment(trace["query"], hits), ANSWER_PROMPT)
            text = reply.text.strip()
            trace |= {"reply": text, "finish": reply.finish_reason,
                      "tokens": [reply.input_tokens, reply.output_tokens]}
            status = judge(text, trace["query"], hits) if reply.usable else "failed"
    except LLMError as err:
        trace["error"], status = err.kind, "failed"
    trace |= {"status": status, "seconds": round(time.monotonic() - started, 2)}
    trace_log.info(json.dumps(trace, ensure_ascii=False))
    return Answer(status, text if status == "answered" else "", hits, trace["trace_id"])
