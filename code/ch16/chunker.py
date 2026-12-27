"""Split parts into chunks that follow the author's structure."""
import re
from dataclasses import asdict, dataclass

from readers import Part

SENTENCE = re.compile(r"(?<=[।?!])\s+|(?<=[a-z)]\.)\s+(?=[A-Z])")


@dataclass(frozen=True)
class Chunk:
    id: str
    text: str        # what is embedded and shown to the model
    source: str      # file name
    section: str
    page: int | None
    department: str

    def record(self) -> dict:
        return asdict(self)


def split_long(text: str, limit: int) -> list[str]:
    """Cut at sentence ends only. One very long sentence stays whole."""
    pieces = [""]
    for sentence in SENTENCE.split(text):
        if pieces[-1] and len(pieces[-1]) + len(sentence) + 1 > limit:
            pieces.append("")
        pieces[-1] = f"{pieces[-1]} {sentence}".strip()
    return pieces


def make_chunks(parts: list[Part], source: str, title: str, department: str = "ALL",
                target: int = 0, limit: int = 1200, prefix: bool = True) -> list[Chunk]:
    """One chunk per paragraph or row. Small neighbours merge until `target` characters."""
    groups: list[dict] = []
    section = ""
    for part in parts:
        if part.kind == "heading":
            section = part.text
            continue
        for piece in split_long(part.text, limit):
            last = groups[-1] if groups else None
            if (last and part.kind == "text" and last["kind"] == "text"
                    and last["section"] == section
                    and len(last["body"]) + len(piece) + 1 <= target):
                last["body"] += "\n" + piece
            else:
                groups.append({"kind": part.kind, "section": section, "body": piece,
                               "page": part.page})
    stem = source.rsplit(".", 1)[0]
    chunks = []
    for number, group in enumerate(groups, 1):
        head = " > ".join(filter(None, [title, group["section"]]))
        text = f"{head}\n{group['body']}" if prefix else group["body"]
        chunks.append(Chunk(f"{stem}-{number:03d}", text, source, group["section"],
                            group["page"], department))
    return chunks
