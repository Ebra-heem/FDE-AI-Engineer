"""The courier help desk of chapter 33, with a trace of every step.

Usage: python pipeline.py "question"
Environment: OPENAI_API_KEY, MODEL, optionally OPENAI_BASE_URL, TRACE_FILE, TEXT_FILE
"""

import hashlib
import json
import math
import os
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import openai

from tracing import Trace

HERE = Path(__file__).resolve().parent
RULES = [
    json.loads(x) for x in (HERE / "rules.jsonl").read_text("utf-8").splitlines()
]
ALIASES = json.loads((HERE / "aliases.json").read_text("utf-8"))
MIN_SCORE = 1.5  # below this, nothing in the rules is about the question
NOT_FOUND = "I did not find a rule about this. Please call 09600-000333."
PRICE = {
    "input": 0.30,
    "output": 1.50,
}  # fictional USD per million tokens, 2026-12-20
SYSTEM = """You are the help desk of the courier company Drutojan. Answer in the
language of the question, in one or two sentences, using the rules below.

"""
PROMPT_SHA = hashlib.sha256(SYSTEM.encode()).hexdigest()[:10]


def words(text: str) -> list[str]:
    """Bangla and Banglish words are followed by their English partner."""
    text = unicodedata.normalize("NFC", text).lower()
    found = re.findall(r"[a-z]+|\d+|[\u0980-\u09ff]+", text)
    return found + [w for word in found for w in ALIASES.get(word, "").split()]


def search(question: str, top: int = 3) -> list[dict]:
    """Rare words count more. A small word search, enough for 14 rules."""
    seen = Counter(w for rule in RULES for w in set(words(rule["text"])))
    found = []
    for rule in RULES:
        shared = set(words(question)) & set(words(rule["text"]))
        score = sum(math.log(1 + len(RULES) / seen[w]) for w in shared)
        found.append({**rule, "score": round(score, 2), "shared": sorted(shared)})
    return sorted(found, key=lambda rule: -rule["score"])[:top]


def answer(question: str, rid: str = "") -> tuple[str, str]:
    trace = Trace(rid, app="desk-13", prompt=PROMPT_SHA)
    with trace.step("request") as whole:
        with trace.step("search") as note:
            rules = search(question)
            note["found"] = [[r["id"], r["version"], r["score"]] for r in rules]
        if rules[0]["score"] < MIN_SCORE:
            text, whole["outcome"] = NOT_FOUND, "not_found"
        else:
            text, whole["outcome"] = ask_model(trace, question, rules), "answered"
        whole["bangla"] = bool(re.search(r"[\u0980-\u09ff]", question))
    trace.texts(question, text)
    return text, trace.rid


def ask_model(trace: Trace, question: str, rules: list[dict]) -> str:
    system = SYSTEM + "\n".join(f"[{r['id']}] {r['text']}" for r in rules)
    with trace.step("model") as note:
        note["model"] = os.environ["MODEL"]
        reply = openai.OpenAI(timeout=60, max_retries=0).chat.completions.create(
            model=note["model"],
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": question},
            ],
            max_completion_tokens=300,
        )
        used = reply.usage
        note["in"], note["out"] = used.prompt_tokens, used.completion_tokens
        usd = note["in"] * PRICE["input"] + note["out"] * PRICE["output"]
        note["usd"] = round(
            usd / 1e6, 8
        )  # with the price of the day, not of the report
        note["finish"] = reply.choices[0].finish_reason
    return (reply.choices[0].message.content or "").strip()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    text, rid = answer(sys.argv[1])
    print(f"{text}\n(Reference: {rid})")
