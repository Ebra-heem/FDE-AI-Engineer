"""Clean extracted text before it is split."""
import re
import unicodedata

# zero width space, soft hyphen, byte order mark. The joiners U+200C and U+200D stay:
# Bangla spelling needs them, as in র‌্যাগিং.
INVISIBLE = re.compile("[\u200b\u00ad\ufeff]")
BANGLA = re.compile("[\u0980-\u09ff]")
# letters that Bijoy-style fonts use for Bangla signs, rare in English text
LEGACY = re.compile("[†‡ˆ‰¨¦Š]")
# a Bangla word that starts with a dependent sign, or has a symbol stuck inside it
DAMAGED = re.compile("^[\u09be-\u09cd\u09d7]|[\u0980-\u09ff][$/)+=<>#*\\\\]"
                     "|[$/(+=<>#*\\\\][\u0980-\u09ff]|[\u09be-\u09cc]{2}")
CLAUSE = re.compile(r"^[\d০-৯]+(?:\.[\d০-৯]+)*\.?\s")
SENTENCE_END = ("।", ".", "?", "!", ":")


def normalize(text: str) -> str:
    """One spelling for each letter, ordinary spaces, nothing invisible."""
    text = INVISIBLE.sub("", unicodedata.normalize("NFC", text))
    return re.sub(r"[^\S\n]+", " ", text).strip()


def looks_legacy(text: str) -> bool:
    """True for text typed with a Bijoy-style font: Latin codes, Bangla only to the eye."""
    letters = sum(c.isalpha() for c in text)
    return letters > 0 and not BANGLA.search(text) and len(LEGACY.findall(text)) / letters > 0.02


def looks_damaged(text: str) -> bool:
    """True when many Bangla words are not possible words. Typical of bad PDF extraction."""
    words = [w.strip("()[]“”\"',;") for w in text.split() if BANGLA.search(w)]
    return bool(words) and sum(bool(DAMAGED.search(w)) for w in words) / len(words) > 0.03


def drop_running_lines(pages: list[list[str]]) -> list[list[str]]:
    """Remove headers, footers and page numbers: edge lines that repeat on most pages."""
    def shape(line: str) -> str:
        return re.sub(r"[\d০-৯]+", "#", line)

    if len(pages) < 3:
        return pages  # too few pages to call anything a pattern
    seen: dict[str, int] = {}
    for page in pages:
        for line in {shape(line) for line in page[:2] + page[-2:]}:
            seen[line] = seen.get(line, 0) + 1
    running = {line for line, count in seen.items() if count > len(pages) / 2}
    return [[line for n, line in enumerate(page)
             if not (shape(line) in running and (n < 2 or n >= len(page) - 2))]
            for page in pages]


def unwrap(lines: list[str]) -> list[str]:
    """Join the lines that a PDF broke in the middle of a sentence."""
    joined: list[str] = []
    for line in lines:
        last = joined[-1] if joined else ""
        # a numbered clause runs until the next number, even if a line ends with a full stop
        ended = is_heading(last) or (last.endswith(SENTENCE_END) and not CLAUSE.match(last))
        if not last or ended or CLAUSE.match(line):
            joined.append(line)
        else:
            joined[-1] += " " + line
    return joined


def is_heading(line: str) -> bool:
    """'2. Borrowing' is a heading; '2.1 Students may ...' is a clause."""
    return bool(re.match(r"^[\d০-৯]+\.\s+\S", line)) and len(line) <= 60 \
        and not line.endswith(SENTENCE_END)
