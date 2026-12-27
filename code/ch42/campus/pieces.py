"""Cut a text into pieces that make sense alone, and turn a text into search words."""

import re
import unicodedata

SIZE = 700  # characters
DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
WORD = re.compile(r"[\w\u0980-\u09ff]+(?:[-/._][\w\u0980-\u09ff]+)*")


def cut(text: str, file: str) -> list[str]:
    """Each piece starts with the file and the headings it stands under."""
    pieces, heads, body = [], {}, []

    def close() -> None:
        if body:
            where = " > ".join([file, *(heads[level] for level in sorted(heads))])
            pieces.append(f"{where}\n" + "\n".join(body))
            body.clear()

    for line in filter(str.strip, text.splitlines()):
        if found := re.match(r"(#+)\s+(.+)", line):
            close()
            level = len(found[1])
            for deeper in [k for k in heads if k >= level]:
                del heads[deeper]
            heads[level] = found[2].strip()
            continue
        if sum(map(len, body)) + len(line) > SIZE:
            close()
        body.append(line.strip())
    close()
    return pieces


def words(text: str) -> list[str]:
    """The same for documents and questions: small letters, one kind of digits."""
    text = unicodedata.normalize("NFC", text)  # one spelling for য়
    return WORD.findall(text.translate(DIGITS).lower())
