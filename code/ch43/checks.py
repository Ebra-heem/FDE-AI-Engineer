"""Plain code that reads the draft before the customer does."""

import json
import re
import unicodedata

PHONES, SITES = {"09600000000"}, {"sawdaghar.example"}
SITE = re.compile(
    r"(?:[\w-]+\.)+(?:com|net|org|bd|shop|xyz|example)\b", re.IGNORECASE
)
NUMBER = re.compile(r"\d+(?:,\d{2,3})*(?:\.\d+)?")
DONE = re.compile(
    r"\b(I|we) (have |just )?(cancell?ed|refunded|changed)|has been (cancell?ed|refunded)"
    r"|বাতিল করে দি(য়েছি|লাম)|refund করে দি(য়েছি|লাম)|cancel kore di(yechi|lam)",
    re.IGNORECASE,
)


def plain(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    return "".join(str(unicodedata.digit(c)) if c.isdigit() else c for c in text)


def numbers(text: str) -> set[str]:
    """2026-12-30 gives 2026, 12 and 30, so "30 December" finds its source too."""
    return {
        n.replace(",", "").lstrip("0") or "0" for n in NUMBER.findall(plain(text))
    }


def problems(draft: str, messages: list[dict]) -> list[str]:
    """Reasons to hold the draft back. `messages`: everything the model has seen."""
    if not draft:
        return ["empty"]
    found = []
    text = plain(draft)
    seen = " ".join(
        m["content"] for m in messages if isinstance(m.get("content"), str)
    )
    allowed = numbers(seen) | {"1", "2", "3"}  # "1." starts a list
    for phone in re.findall(r"\d(?:[\s-]?\d){9,}", text):
        digits = re.sub(r"\D", "", phone).removeprefix("88")
        if digits not in PHONES:
            found.append("a phone number that is not ours")
        text = text.replace(phone, " ")
    if stray := numbers(text) - allowed:
        found.append(f"numbers without a source: {', '.join(sorted(stray))}")
    if any(site.lower() not in SITES for site in SITE.findall(text)):
        found.append("a link that is not ours")
    cancelled = any(
        json.loads(m["content"]).get("status") == "cancelled"
        for m in messages
        if m["role"] == "tool"
    )
    if DONE.search(text) and not cancelled:
        found.append("says that it did something it cannot do")
    return found
