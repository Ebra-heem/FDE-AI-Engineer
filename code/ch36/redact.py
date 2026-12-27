"""Replace private data with numbered placeholders, and put it back in the answer.

Usage: python redact.py "text"
"""

import json
import re
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

FORMATS = json.loads(Path(__file__).with_name("formats.json").read_text("utf-8"))
PLACEHOLDER = re.compile(r"\[[A-Z]+_\d+\]")
GAP = r"[\s-]?"
SHAPES = {
    # Order matters: what is found first is gone before the next pattern looks
    "SECRET": r"\b(?:sk-[\w-]{16,}|AKIA[A-Z0-9]{16}|eyJ[\w-]{10,}\.[\w-]+\.[\w-]+)"
    r"|(?<=password[ :=])\s*\S+|(?<=পাসওয়ার্ড[ :=])\s*\S+|(?<=\bpin[ :=])\s*\d{4,6}\b",
    "EMAIL": r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+",
    **FORMATS,  # the customer's own id formats, from the customer
    "CARD": rf"(?<!\d)\d(?:{GAP}\d){{12,18}}(?!\d)",
    "PHONE": rf"(?<!\d)(?:\+?88{GAP})?0{GAP}1{GAP}[3-9](?:{GAP}\d){{8}}(?!\d)",
    "PASSPORT": r"\b[A-Z]{1,2}\d{7,8}\b",
    "NID": r"(?<!\d)(?:\d{17}|\d{13}|\d{10})(?!\d)",
}


def luhn(number: str) -> bool:
    """The check digit of payment cards. A random number passes 1 time in 10."""
    digits = [int(d) for d in number if d.isdigit()][::-1]
    twice = [sum(divmod(2 * d, 10)) for d in digits[1::2]]
    return (sum(digits[::2]) + sum(twice)) % 10 == 0


def latin_digits(text: str) -> str:
    """Same length as before, so that positions stay true. ৭ becomes 7."""
    return "".join(str(unicodedata.digit(c)) if c.isdecimal() else c for c in text)


@dataclass
class Scrubbed:
    text: str
    private: dict[str, str] = field(default_factory=dict)  # placeholder -> original

    def counts(self) -> dict[str, int]:
        """What may go into a log: how many of each kind, never the values."""
        return dict(Counter(key[1:].rsplit("_", 1)[0] for key in self.private))

    def restore(self, answer: str) -> tuple[str, list[str]]:
        """Only for the person who wrote the question. Secrets never come back.

        Also returns placeholders that the model made up.
        """
        unknown = [k for k in PLACEHOLDER.findall(answer) if k not in self.private]

        def back(found: re.Match) -> str:
            key = found[0]
            return key if key.startswith("[SECRET_") else self.private.get(key, key)

        return PLACEHOLDER.sub(back, answer), unknown


def scrub(text: str, names: list[str] = ()) -> Scrubbed:
    """`names`: people we already know from the login, the order or the form."""
    result = Scrubbed(unicodedata.normalize("NFC", text))
    # A visitor who types [PHONE_1] must not receive somebody's number
    result.text = re.sub(r"\[([A-Z]+_\d+)\]", r"(\1)", result.text)
    for name in sorted(filter(None, map(str.strip, names)), key=len, reverse=True):
        name = unicodedata.normalize("NFC", name)
        shape = re.compile(re.escape(latin_digits(name)), re.IGNORECASE)
        _replace(result, "PRIVATE", shape)
    for kind, shape in SHAPES.items():
        check = luhn if kind == "CARD" else None
        _replace(result, kind, re.compile(shape, re.IGNORECASE), check)
    return result


def _replace(result: Scrubbed, kind: str, shape: re.Pattern, check=None) -> None:
    known = {value: key for key, value in result.private.items()}
    out, last, text = [], 0, result.text
    for found in shape.finditer(latin_digits(text)):
        value = text[found.start() : found.end()]
        if check and not check(found[0]):
            continue
        if value not in known:
            number = sum(key.startswith(f"[{kind}_") for key in result.private) + 1
            known[value] = f"[{kind}_{number}]"
            result.private[known[value]] = value
        out += [text[last : found.start()], known[value]]
        last = found.end()
    result.text = "".join(out) + text[last:]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    done = scrub(sys.argv[1])
    print(done.text)
    print("removed:", done.counts())
