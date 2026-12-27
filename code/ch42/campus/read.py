"""One file in, clean text out. Headings become lines that start with #."""

import re
import subprocess
import tempfile
import unicodedata
from pathlib import Path

import openpyxl
from docx import Document
from docx.table import Table
from pypdf import PdfReader


class Unreadable(Exception):
    """Nothing useful came out. A person has to look at the file."""


def read(path: Path) -> str:
    readers = {
        ".docx": _docx,
        ".xlsx": _xlsx,
        ".pdf": _pdf,
        ".md": _plain,
        ".txt": _plain,
    }
    if path.suffix.lower() not in readers:
        raise Unreadable(f"no reader for {path.suffix}")
    text = unicodedata.normalize("NFC", readers[path.suffix.lower()](path))
    if len(re.findall(r"\w", text)) < 30:
        raise Unreadable("almost no text")
    return text


def _plain(path: Path) -> str:
    return path.read_text("utf-8-sig")


def _rows(head: list[str], rows: list[list[str]]) -> str:
    """Every row carries its column names: "Program: BBA; Per credit (BDT): 3600"."""
    return "\n".join(
        "; ".join(f"{h}: {c}" for h, c in zip(head, r) if c) for r in rows
    )


def _docx(path: Path) -> str:
    lines = []
    for block in Document(path).iter_inner_content():
        if isinstance(block, Table):
            head, *rows = [[c.text.strip() for c in row.cells] for row in block.rows]
            lines.append(_rows(head, rows))
        else:
            style = block.style.name or ""
            mark = "# " if style.startswith(("Heading", "Title")) else ""
            lines.append(mark + block.text)
    return "\n".join(lines)


def _xlsx(path: Path) -> str:
    parts = []
    for sheet in openpyxl.load_workbook(path, data_only=True):
        rows = [
            ["" if c is None else str(c).strip() for c in row]
            for row in sheet.iter_rows(values_only=True)
        ]
        rows = [row for row in rows if any(row)]
        # The first row with two or more filled cells is the header, above it is a title
        start = next(
            (i for i, r in enumerate(rows) if sum(map(bool, r)) > 1), len(rows)
        )
        parts += [f"# {' '.join(filter(None, row))}" for row in rows[:start]]
        if start < len(rows):
            parts.append(_rows(rows[start], rows[start + 1 :]))
    return "\n".join(parts)


def _pdf(path: Path) -> str:
    text = "\n".join(page.extract_text() for page in PdfReader(path).pages)
    lines = (text if len(text.strip()) > 30 else _ocr(path)).splitlines()
    lines = [line.strip() for line in lines if line.strip()]
    # A PDF has no headings. A short line without an end, before a long one, is one
    for i, line in enumerate(lines[:-1]):
        if len(line) < 40 < len(lines[i + 1]) and not re.search(r"[.।:;,\d]$", line):
            lines[i] = "# " + line
    return "\n".join(lines)


def _ocr(path: Path) -> str:
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(
            ["pdftoppm", "-r", "200", "-png", str(path), f"{folder}/p"], check=True
        )
        pages = [
            subprocess.run(
                ["tesseract", str(image), "-", "-l", "ben+eng"],
                check=True, capture_output=True, text=True,
            ).stdout
            for image in sorted(Path(folder).glob("*.png"))
        ]  # fmt: skip
    return "\n".join(pages)
