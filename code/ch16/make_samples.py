"""Create the invented sample documents. Needs LibreOffice and poppler-utils.

Usage: python make_samples.py samples
"""
import shutil
import subprocess
import sys
from pathlib import Path

from docx import Document
from openpyxl import Workbook
from PIL import Image

RULES = [
    ("১. উপস্থিতি", [
        "১.১ প্রতিটি কোর্সে অন্তত ৭৫ শতাংশ ক্লাসে উপস্থিত থাকতে হবে। এর কম হলে শিক্ষার্থী সেমিস্টার ফাইনালে বসার অনুমতি পাবে না।",
        "১.২ অসুস্থতা বা পারিবারিক জরুরি কারণে অনুপস্থিত থাকলে সাত কার্যদিবসের মধ্যে প্রমাণসহ বিভাগীয় প্রধানের কাছে আবেদন করতে হবে। আবেদন মঞ্জুর হলে উপস্থিতির শর্ত ৬০ শতাংশ পর্যন্ত শিথিল করা যায়।",
        "১.৩ কোনো শিক্ষার্থী টানা চার সপ্তাহ অনুপস্থিত থাকলে তার নিবন্ধন স্থগিত হবে।"]),
    ("২. পরীক্ষা", [
        "২.১ পরীক্ষা শুরুর ৩০ মিনিট পরে কেউ হলে প্রবেশ করতে পারবে না। প্রথম এক ঘণ্টার মধ্যে কেউ হল ত্যাগ করতে পারবে না।",
        "২.২ মোবাইল ফোন, স্মার্ট ঘড়ি বা যোগাযোগের অন্য কোনো যন্ত্র পরীক্ষার হলে নেওয়া নিষিদ্ধ। পাওয়া গেলে ঐ কোর্সের পরীক্ষা বাতিল হবে এবং বিষয়টি শৃঙ্খলা কমিটিতে যাবে।",
        "২.৩ মিডটার্মে অনুপস্থিত থাকলে মেক-আপ পরীক্ষার জন্য তিন দিনের মধ্যে আবেদন করতে হবে। মেক-আপ পরীক্ষায় সর্বোচ্চ ৮০ শতাংশ নম্বর গণনা করা হবে।"]),
    ("৩. ফল ও পুনর্মূল্যায়ন", [
        "৩.১ চূড়ান্ত পরীক্ষা শেষ হওয়ার ২১ দিনের মধ্যে ফল প্রকাশ করা হবে।",
        "৩.২ খাতা পুনর্মূল্যায়নের আবেদন ফল প্রকাশের দশ দিনের মধ্যে করতে হবে। নম্বর বাড়লে আবেদন ফি ফেরত দেওয়া হবে।",
        "৩.৩ একই কোর্সে তিনবার অকৃতকার্য হলে শিক্ষার্থীকে একাডেমিক কাউন্সিলের সঙ্গে সাক্ষাৎ করতে হবে।"]),
    ("৪. বৃত্তি", [
        "৪.১ সিজিপিএ ৩.৭৫ বা তার বেশি হলে পরের সেমিস্টারের টিউশন ফির ২৫ শতাংশ মওকুফ হবে। সিজিপিএ ৩.৯০ বা তার বেশি হলে মওকুফ হবে ৫০ শতাংশ।",
        "৪.২ আর্থিক সংকটে থাকা শিক্ষার্থী বছরে একবার কল্যাণ তহবিলে আবেদন করতে পারবে। আবেদনের সঙ্গে অভিভাবকের আয়ের সনদ দিতে হবে।"]),
    ("৫. শৃঙ্খলা", [
        "৫.১ র‌্যাগিং, হয়রানি বা হুমকির অভিযোগ প্রক্টর অফিসে লিখিতভাবে বা ফোনে জানানো যাবে। অভিযোগকারীর পরিচয় গোপন রাখা হবে।",
        "৫.২ অ্যাসাইনমেন্ট বা থিসিসে অন্যের লেখা নিজের বলে জমা দিলে ঐ কাজে শূন্য নম্বর দেওয়া হবে। দ্বিতীয়বার হলে এক সেমিস্টারের জন্য বহিষ্কার।"]),
]
LIBRARY = [
    ("1. Opening hours", [
        "1.1 The library is open from 9 am to 8 pm, Saturday to Thursday. During final examinations it stays open until 11 pm. It is closed on Fridays and public holidays.",
        "1.2 The reading room on the ground floor may be used without a library card, but bags must be left at the counter."]),
    ("2. Borrowing", [
        "2.1 Undergraduate students may borrow three books at a time for 14 days. Postgraduate students may borrow six books at a time for 30 days.",
        "2.2 A loan can be renewed once, online or at the desk, unless another reader has reserved the book. Reference books and journals cannot be borrowed.",
        "2.3 A reserved book is kept at the desk for two days. After that it goes to the next reader in the queue."]),
    ("3. Late and lost books", [
        "3.1 The fine for a late book is 5 taka per day for each book. Borrowing is blocked while the total fine is above 100 taka.",
        "3.2 A reader who loses a book must replace it with the same edition, or pay twice the current price. The library decides the price from two booksellers."]),
    ("4. Computers and printing", [
        "4.1 Each student may use a library computer for two hours a day. Installing software is not allowed.",
        "4.2 Printing costs 3 taka per black and white page and 12 taka per colour page. The first 50 pages in each semester are free."]),
    ("5. Study rooms", [
        "5.1 Groups of three to eight students may book a study room up to seven days ahead. If nobody arrives within 15 minutes, the booking is cancelled.",
        "5.2 Food is not allowed in study rooms. Water in a closed bottle is fine."]),
]
FEES = [("CSE", "B.Sc.", 5500, 12000), ("EEE", "B.Sc.", 5200, 12000), ("BBA", "BBA", 4800, 9000),
        ("English", "BA", 3600, 7000), ("Law", "LLB", 4500, 8000), ("Pharmacy", "B.Pharm.", 6000, 15000)]

MANIFEST = """file,title,department
rules.docx,একাডেমিক বিধিমালা ২০২৬,ALL
rules_print.pdf,একাডেমিক বিধিমালা ২০২৬ (মুদ্রিত),ALL
library.pdf,Library Rules 2026,ALL
fees.xlsx,Nabadiganta University: fees for 2026,ALL
old_notice.docx,পুরোনো নোটিশ,ALL
scan.pdf,স্ক্যান করা নোটিশ,ALL
hostel.pdf,Hostel Rules 2026,ALL
"""


def policy(path: Path, title: str, sections: list, footer: str, table: list | None = None) -> None:
    document = Document()
    part = document.sections[0]
    part.page_height = part.page_height // 2  # short pages, so the running lines repeat
    part.header.paragraphs[0].text = title
    part.footer.paragraphs[0].text = footer
    document.add_heading(title, level=0)
    for heading, clauses in sections:
        document.add_heading(heading, level=1)
        for clause in clauses:
            document.add_paragraph(clause)
    if table:
        document.add_heading(table[0], level=1)
        grid = document.add_table(rows=0, cols=len(table[1]))
        for row in table[1:]:
            for cell, value in zip(grid.add_row().cells, row):
                cell.text = value
    document.save(path)


def fees(path: Path) -> None:
    book = Workbook()
    sheet = book.active
    sheet.title = "Fees 2026"
    sheet.append(["Nabadiganta University: fees for 2026"])
    sheet.merge_cells("A1:E1")
    sheet.append([])
    sheet.append(["Department", "Degree", "Per credit (taka)", "Lab fee (taka)", "15 credits (taka)"])
    for number, row in enumerate(FEES, start=4):
        sheet.append([*row, f"=C{number}*15+D{number}"])
    book.save(path)


def to_pdf(source: Path) -> None:
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir",
                    str(source.parent), str(source)], check=True, capture_output=True)


def main(folder: str) -> int:
    if not (shutil.which("soffice") and shutil.which("pdftoppm")):
        print("LibreOffice (soffice) and poppler-utils (pdftoppm) are needed", file=sys.stderr)
        return 2
    out = Path(folder)
    out.mkdir(exist_ok=True)
    policy(out / "rules.docx", "একাডেমিক বিধিমালা ২০২৬", RULES, "নবদিগন্ত বিশ্ববিদ্যালয়", [
        "৬. যোগাযোগ", ["দপ্তর", "কক্ষ", "সময়"],
        ["পরীক্ষা নিয়ন্ত্রক", "এ-২০৪", "সকাল ১০টা থেকে বিকেল ৪টা"],
        ["কল্যাণ তহবিল", "বি-১১০", "রবি ও মঙ্গলবার, সকাল ১০টা থেকে দুপুর ১টা"],
        ["প্রক্টর অফিস", "এ-০০৩", "সব সময়"]])
    shutil.copy(out / "rules.docx", out / "rules_print.docx")
    to_pdf(out / "rules_print.docx")
    (out / "rules_print.docx").unlink()
    subprocess.run(["pdftoppm", "-r", "150", "-singlefile", "-png", str(out / "rules_print.pdf"),
                    str(out / "scan")], check=True)
    Image.open(out / "scan.png").convert("L").save(out / "scan.pdf", resolution=150)
    (out / "scan.png").unlink()
    policy(out / "library.docx", "Library Rules 2026", LIBRARY, "Nabadiganta University Library")
    to_pdf(out / "library.docx")
    (out / "library.docx").unlink()  # the customer only sent the PDF
    fees(out / "fees.xlsx")
    old = Document()
    old.add_paragraph("wek¦we`¨vjq").runs[0].font.name = "SutonnyMJ"
    old.add_paragraph("Avgvi †mvbvi evsjv").runs[0].font.name = "SutonnyMJ"
    old.save(out / "old_notice.docx")
    (out / "notes.txt").touch()  # somebody's stray file
    (out / "manifest.csv").write_text(MANIFEST, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]) if len(sys.argv) == 2 else 2)
