import shutil
from pathlib import Path

import pytest

from poc import cut, right
from read_files import read

REAL = Path(__file__).with_name("real")
RUNBOOK = REAL / "IT_Runbook_FINAL_v7.docx"


def test_the_simple_reader_loses_the_table():
    assert "hotspot" not in read(RUNBOOK, simple=True)
    assert "Error: 809; Why: Home router blocks it; What to do: Mobile" in read(
        RUNBOOK
    )


def test_the_simple_reader_gets_nothing_from_a_scan():
    assert read(REAL / "printer guide scan.pdf", simple=True).strip() == ""


@pytest.mark.skipif(not shutil.which("tesseract"), reason="needs tesseract")
def test_ocr_reads_the_scan():
    text = read(REAL / "printer guide scan.pdf")
    assert "4417" in text and "60 seconds" in text


def test_sheet_rows():
    assert "Night, 22:00 to 08:00, 2290, do not call for printer" in read(
        REAL / "oncall.xlsx"
    )


def test_a_heading_starts_a_new_piece():
    assert cut("# A\none\n# B\ntwo") == ["# A\none\n", "# B\ntwo\n"]
    assert len(cut("# A\n" + ("x" * 300 + "\n") * 3)) == 3


def test_right():
    row = {"must": ["3|three", "head"], "not": ["60"]}
    assert right(row, "The Head must ask three days before")
    assert not right(row, "The head must ask 3 days before, not 60")
