"""Makes two folders with the same facts: tidy/ (what people send for a demo) and
real/ (what is really on the shared drive). The bank and all facts are made up.

Needs LibreOffice and pdftoppm. The made folders are already in this repository.
"""

import shutil
import subprocess
from pathlib import Path

from docx import Document
from openpyxl import Workbook
from PIL import Image

TIDY = """# Password
A password is valid for 90 days. After 5 wrong tries the account is locked for 30 minutes.
The IT desk can unlock it earlier when the employee calls from the desk phone.

# VPN
Error 809: the home router blocks the VPN. Use a mobile hotspot, then call the IT desk.
Error 691: the password has expired. Change it from an office computer first.
Error 720: the VPN client is old. Install version 7.2 from the software center.
VPN works from Bangladesh only. For a trip abroad, the head of the department must ask
the IT desk 3 working days before.

# Printer
When the printer on floor 4 shows "offline", turn it off, wait 60 seconds, turn it on.
Toner is changed by the vendor. Call extension 4417.
Colour printing is only for the marketing and the card department.

# On call
At night (22:00 to 08:00) call 2290. On Friday and Saturday call 2291.
"""


def save_docx(path: Path, parts: list) -> None:
    document = Document()
    for part in parts:
        if isinstance(part, list):
            table = document.add_table(rows=0, cols=len(part[0]))
            table.style = "Table Grid"
            for row in part:
                for cell, text in zip(table.add_row().cells, row):
                    cell.text = text
        elif part.startswith("# "):
            document.add_heading(part[2:], 1)
        else:
            document.add_paragraph(part)
    document.save(path)


def main() -> None:
    for name in ("tidy", "real"):
        shutil.rmtree(name, ignore_errors=True)
        Path(name).mkdir()
    Path("tidy/runbook.md").write_text(TIDY, "utf-8")
    real = Path("real")
    save_docx(
        real / "IT_Runbook_FINAL_v7.docx",
        [
            "# Password",
            "A password is valid for 90 days. After 5 wrong tries the account is locked "
            "for 30 minutes. The IT desk can unlock it earlier when the employee calls "
            "from the desk phone.",
            "# VPN",
            "Find the error number in the table and do what it says.",
            [
                ["Error", "Why", "What to do"],
                ["809", "Home router blocks it", "Mobile hotspot, then call IT desk"],
                ["691", "Password has expired", "Change it from an office computer"],
                ["720", "VPN client is old", "Install 7.2 from the software center"],
            ],
            "VPN works from Bangladesh only. For a trip abroad, the head of the "
            "department must ask the IT desk 3 working days before.",
        ],
    )
    save_docx(
        real / "IT_Runbook_v5_OLD.docx",
        [
            "# Password",
            "A password is valid for 60 days. After 3 wrong tries the account is locked "
            "and only the IT desk can unlock it.",
            "# VPN",
            "VPN works from every country. No request is needed.",
        ],
    )
    save_docx(
        Path("printer.docx"),
        [
            "# Printer",
            'When the printer on floor 4 shows "offline", turn it off, wait 60 seconds, '
            "turn it on.",
            "Toner is changed by the vendor. Call extension 4417.",
            "Colour printing is only for the marketing and the card department.",
        ],
    )
    subprocess.run(
        ["soffice", "--headless", "--convert-to", "pdf", "printer.docx"], check=True
    )
    subprocess.run(["pdftoppm", "-r", "150", "-gray", "-png", "printer.pdf", "page"])
    page = next(Path().glob("page*.png"))
    # A photo of paper: slightly turned, and no text inside the PDF any more
    Image.open(page).rotate(0.7, fillcolor=255).convert("L").save(
        real / "printer guide scan.pdf", resolution=150
    )
    for path in ("printer.docx", "printer.pdf", page):
        Path(path).unlink()
    book = Workbook()
    sheet = book.active
    sheet.append(["IT desk, on call list 2026"])
    sheet.append([])
    sheet.append(["When", None, "Phone", "Remark"])
    sheet.append(["Night", "22:00 to 08:00", 2290, "do not call for printer"])
    sheet.append(["Friday, Saturday", "all day", 2291, None])
    sheet.merge_cells("A1:D1")
    book.save(real / "oncall.xlsx")


if __name__ == "__main__":
    main()
