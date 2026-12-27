"""Text from the customer's files. `simple` is what most people write on day 2."""

import subprocess
import tempfile
from pathlib import Path

import openpyxl
from docx import Document
from docx.table import Table
from pypdf import PdfReader


def read(path: Path, simple: bool = False) -> str:
    kind = path.suffix.lower()
    if kind in (".md", ".txt"):
        return path.read_text("utf-8")
    if kind == ".docx":
        document = Document(path)
        if simple:
            return "\n".join(p.text for p in document.paragraphs)
        return "\n".join(_block(b) for b in document.iter_inner_content())
    if kind == ".xlsx":
        return "\n".join(_sheets(path))
    if kind == ".pdf":
        text = "\n".join(page.extract_text() for page in PdfReader(path).pages)
        return text if simple or text.strip() else _ocr(path)
    return ""


def _block(block) -> str:
    if not isinstance(block, Table):
        heading = (block.style.name or "").startswith("Heading")
        return ("# " if heading else "") + block.text
    head, *rows = ([cell.text for cell in row.cells] for row in block.rows)
    # Every row carries its column names, so a row makes sense on its own
    return "\n".join("; ".join(f"{h}: {c}" for h, c in zip(head, r)) for r in rows)


def _sheets(path: Path):
    for sheet in openpyxl.load_workbook(path, data_only=True):
        for row in sheet.iter_rows(values_only=True):
            cells = [str(cell) for cell in row if cell is not None]
            if cells:
                yield ", ".join(cells)


def _ocr(path: Path) -> str:
    """Needs pdftoppm and tesseract with English and Bangla."""
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(
            ["pdftoppm", "-r", "200", "-png", str(path), f"{folder}/p"], check=True
        )
        pages = [
            subprocess.run(
                ["tesseract", str(image), "-", "-l", "eng+ben"],
                check=True, capture_output=True, text=True,
            ).stdout
            for image in sorted(Path(folder).glob("*.png"))
        ]  # fmt: skip
    return "\n".join(pages)
