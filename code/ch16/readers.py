"""Turn PDF, Word and Excel files into the same simple list of parts."""
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from docx import Document as WordFile
from docx.table import Table
from openpyxl import load_workbook
from pypdf import PdfReader

from clean import (drop_running_lines, is_heading, looks_damaged, looks_legacy, normalize,
                   unwrap)


class Unreadable(Exception):
    """The file cannot be used as it is. The message says what to ask for."""


@dataclass(frozen=True)
class Part:
    kind: str  # heading, text or row
    text: str
    page: int | None = None


@dataclass
class Content:
    parts: list[Part]
    warnings: list[str] = field(default_factory=list)


def row_sentence(header: list[str], row: list[str]) -> str:
    """'Department CSE: Degree B.Sc.; Per credit (taka) 5500.' A row that stands alone."""
    rest = "; ".join(f"{name} {value}" for name, value in zip(header[1:], row[1:]) if value)
    return f"{header[0]} {row[0]}: {rest}."


def read_docx(path: Path) -> Content:
    parts = []
    for block in WordFile(str(path)).iter_inner_content():  # keeps the order of the page
        if isinstance(block, Table):
            rows = [[normalize(cell.text) for cell in row.cells] for row in block.rows]
            parts += [Part("row", row_sentence(rows[0], row)) for row in rows[1:]]
            continue
        text = normalize(block.text)
        style = block.style.name if block.style else ""
        if text and style != "Title":
            parts.append(Part("heading" if style.startswith("Heading") else "text", text))
    return Content(parts)


def pdf_pages(path: Path) -> tuple[list[str], list[str]]:
    """Text of each page. Tries a second tool when the first one breaks the Bangla."""
    pages = [page.extract_text() for page in PdfReader(path).pages]
    if not "".join(pages).strip():
        raise Unreadable("no text layer: a scan. Ask for the original file, or use OCR")
    if not looks_damaged("\n".join(pages)):
        return pages, []
    if shutil.which("pdftotext"):
        output = subprocess.run(["pdftotext", str(path), "-"], capture_output=True, check=True,
                                timeout=120).stdout.decode("utf-8")
        if not looks_damaged(output):
            return output.rstrip("\f\n").split("\f"), ["pypdf broke the Bangla; used pdftotext"]
    raise Unreadable("the text layer is damaged. Ask for the Word file, or use OCR")


def read_pdf(path: Path) -> Content:
    pages, warnings = pdf_pages(path)
    lines = [[line for line in map(normalize, page.splitlines()) if line] for page in pages]
    # one list of (line, page) for the whole file, so a sentence can cross a page break
    parts, flat, where = [], [], []
    for number, page in enumerate(drop_running_lines(lines), 1):
        flat += page
        where += [number] * len(page)
    position = 0
    for text in unwrap(flat):
        parts.append(Part("heading" if is_heading(text) else "text", text, where[position]))
        used = 0
        while used < len(text):  # step over the lines that went into this text
            used += len(flat[position]) + 1
            position += 1
    return Content(parts, warnings)


def read_xlsx(path: Path) -> Content:
    parts, warnings = [], []
    values, formulas = load_workbook(path, data_only=True), load_workbook(path)
    for sheet in values:
        header: list[str] = []
        parts.append(Part("heading", sheet.title))
        empty = 0
        for number, row in enumerate(sheet.iter_rows(values_only=True), 1):
            cells = ["" if value is None else normalize(str(value)) for value in row]
            empty += sum(value is None and formula.value is not None
                         for value, formula in zip(row, formulas[sheet.title][number]))
            if not header:
                if sum(map(bool, cells)) >= 2:  # a title row has only one filled cell
                    header = cells
            elif any(cells):
                parts.append(Part("row", row_sentence(header, cells)))
        if empty:
            warnings.append(f"{sheet.title}: {empty} formulas have no saved result; "
                            "open the file in Excel and save it")
    return Content(parts, warnings)


READERS = {".docx": read_docx, ".pdf": read_pdf, ".xlsx": read_xlsx}


def read(path: Path) -> Content:
    reader = READERS.get(path.suffix.lower())
    if reader is None:
        raise Unreadable(f"no reader for {path.suffix or 'a file without a suffix'}")
    content = reader(path)
    text = "\n".join(part.text for part in content.parts)
    if not re.search(r"\w", text):
        raise Unreadable("the file is empty")
    if looks_legacy(text):
        raise Unreadable("old Bangla font (Bijoy style). Convert to Unicode and check by eye")
    return content
