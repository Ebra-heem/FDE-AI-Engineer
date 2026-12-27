"""Ask for an answer with sources, then check the sources with plain code."""
import re
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import BaseModel, ValidationError

from llm_client import LLMClient, LLMError
from rag import NOT_FOUND, augment, numbers
from store import Hit
from words import words

PROMPT = Path(__file__).with_name("cite_prompt.txt").read_text(encoding="utf-8")
FENCE = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.DOTALL)
MIN_QUOTE_WORDS = 3


class Citation(BaseModel):
    id: str
    quote: str


class Draft(BaseModel):
    """What the model claims. Nothing in it is trusted yet."""
    answer: str
    citations: list[Citation]


@dataclass
class Checked:
    status: str  # answered, not_found, unsupported or failed
    answer: str = ""
    citations: list[Citation] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


def holds_quote(quote: str, body: str) -> bool:
    """The quote's words stand in the passage, in the same order, without gaps.

    Case, punctuation, line breaks and Bangla or English digits make no difference.
    """
    wanted = words(quote)
    return len(wanted) >= MIN_QUOTE_WORDS and f" {' '.join(wanted)} " in f" {' '.join(words(body))} "


def check(text: str, question: str, hits: list[Hit]) -> Checked:
    text = text.strip()
    match = FENCE.match(text)
    try:
        draft = Draft.model_validate_json(match[1] if match else text)
    except ValidationError:
        return Checked("unsupported", problems=["reply is not the JSON we asked for"])
    if draft.answer.strip() == NOT_FOUND:
        return Checked("not_found")

    sent, good, problems = {hit.id: hit.body for hit in hits}, [], []
    for citation in draft.citations:
        if citation.id not in sent:
            problems.append(f"{citation.id}: we never sent this id")
        elif not holds_quote(citation.quote, sent[citation.id]):
            problems.append(f"{citation.id}: the quote is not in the passage")
        elif citation not in good:
            good.append(citation)
    if not good:
        return Checked("unsupported", problems=problems or ["no citation"])

    allowed = numbers(question).union(*(numbers(sent[c.id]) for c in good))
    if stray := numbers(draft.answer) - allowed:
        problems.append(f"numbers not in the cited passages: {', '.join(sorted(stray))}")
        return Checked("unsupported", problems=problems)
    if NOT_FOUND in draft.answer:
        return Checked("unsupported", problems=[*problems, "answers and refuses at once"])
    return Checked("answered", draft.answer.strip(), good, problems)


def grounded_answer(client: LLMClient, question: str, hits: list[Hit]) -> Checked:
    if not hits:
        return Checked("not_found")
    try:
        reply = client.ask(augment(question, hits), PROMPT)
    except LLMError as error:
        return Checked("failed", problems=[error.kind])
    if not reply.usable:
        return Checked("failed", problems=[f"finish_reason={reply.finish_reason}"])
    return check(reply.text, question, hits)
