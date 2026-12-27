"""Makes docs/, the untidy folder of Nabadiganta University. All rules are made up.

Needs LibreOffice, pdftoppm and a Bangla font. The made folder is in the repository.
"""

import shutil
import subprocess
from pathlib import Path

from docx import Document
from openpyxl import Workbook
from PIL import Image

DOCS = Path("docs")


def docx(path: Path, title: str, parts: list) -> None:
    document = Document()
    document.core_properties.title = title
    document.add_heading(title, 0)
    for part in parts:
        if isinstance(part, list):
            table = document.add_table(rows=0, cols=len(part[0]))
            for row in part:
                for cell, text in zip(table.add_row().cells, row):
                    cell.text = text
        elif part.startswith("# "):
            document.add_heading(part[2:], 1)
        else:
            document.add_paragraph(part)
    path.parent.mkdir(parents=True, exist_ok=True)
    document.save(path)


def pdf(path: Path, title: str, parts: list, scan: bool = False) -> None:
    source = path.with_suffix(".docx")
    docx(source, title, parts)
    subprocess.run(
        ["soffice", "--headless", "--convert-to", "pdf", "--outdir", path.parent, source],
        check=True, capture_output=True,
    )  # fmt: skip
    source.unlink()
    if scan:
        page = path.with_suffix("")
        subprocess.run(
            ["pdftoppm", "-r", "200", "-gray", "-png", path, page], check=True
        )
        image = next(path.parent.glob(f"{page.name}*.png"))
        Image.open(image).rotate(0.5, fillcolor=255).save(path, resolution=200)
        image.unlink()


def xlsx(path: Path, rows: list) -> None:
    book = Workbook()
    for row in rows:
        book.active.append(row)
    path.parent.mkdir(parents=True, exist_ok=True)
    book.save(path)


def main() -> None:
    shutil.rmtree(DOCS, ignore_errors=True)
    docx(
        DOCS / "all/admission-guide-2027.docx",
        "ভর্তি নির্দেশিকা ২০২৭",
        [
            "# আবেদন",
            "অনলাইনে আবেদন করতে হবে ১০ জানুয়ারি থেকে ১৫ ফেব্রুয়ারি ২০২৭-এর মধ্যে। "
            "আবেদন ফি ৮০০ টাকা, ফেরতযোগ্য নয়।",
            "# যোগ্যতা",
            "এসএসসি ও এইচএসসি মিলিয়ে মোট GPA কমপক্ষে ৭.৫০ থাকতে হবে, এবং কোনোটিতে "
            "৩.০০-এর কম হলে আবেদন করা যাবে না।",
            "# ভর্তি বাতিল",
            "ক্লাস শুরুর আগে ভর্তি বাতিল করলে ভর্তি ফি-র ৭৫% ফেরত দেওয়া হয়। ক্লাস শুরুর "
            "পরে কোনো টাকা ফেরত দেওয়া হয় না।",
        ],
    )
    xlsx(
        DOCS / "all/tuition-fees.xlsx",
        [
            ["Tuition fees, Spring 2027"],
            [],
            ["Program", "Admission fee (BDT)", "Per credit (BDT)", "Total credits"],
            ["BSc in CSE", 18000, 4200, 148],
            ["BSc in EEE", 18000, 4000, 150],
            ["BBA", 15000, 3600, 126],
            ["LLB", 15000, 3200, 132],
        ],
    )
    pdf(
        DOCS / "all/exam-rules.pdf",
        "Examination Rules",
        [
            "# Attendance",
            "A student needs 70% attendance to sit for the final exam. From 60% to 69% the "
            "student may sit after paying a fine of 1000 taka per course. Below 60% the "
            "student cannot sit.",
            "# Late arrival",
            "Nobody may enter the exam hall after the first 30 minutes. Nobody may leave "
            "in the first 60 minutes.",
            "# Improvement exam",
            "A student with a grade below B may take one improvement exam per course. The "
            "fee is 3000 taka. The better of the two grades counts.",
            "# Calculators",
            [
                ["Model", "Allowed"],
                ["fx-991EX", "Yes"],
                ["fx-991CW", "No"],
                ["Any phone or smart watch", "No"],
            ],
        ],
    )
    pdf(
        DOCS / "all/hall-rules-scan.pdf",
        "আবাসিক হলের নিয়ম",
        [
            "# সময়",
            "রাত ১০টার মধ্যে হলে ফিরতে হবে। দেরি হলে আগে হল সুপারকে জানাতে হবে।",
            "# সিট ভাড়া",
            "সিট ভাড়া মাসে ২৫০০ টাকা। প্রতি মাসের ১০ তারিখের মধ্যে দিতে হবে।",
            "# অতিথি",
            "অতিথি বিকাল ৫টা পর্যন্ত থাকতে পারবেন। রাতে অতিথি রাখা নিষেধ।",
        ],
        scan=True,
    )
    path = DOCS / "all/library.md"
    path.write_text(
        "# Library\n\n## Borrowing\nStudents may borrow 4 books for 14 days. Teachers may "
        "borrow 10 books for 60 days.\n\n## Fine\nThe fine is 5 taka for each book and "
        "each day. A lost book costs its price and 200 taka.\n\n## Hours\nSunday to "
        "Thursday 8:30 to 20:00. Saturday 10:00 to 16:00. Closed on Friday.\n",
        "utf-8",
    )
    docx(
        DOCS / "all/scholarship.docx",
        "Scholarship Policy",
        [
            "# Merit scholarship",
            "The waiver on tuition depends on the semester GPA:",
            [
                ["Semester GPA", "Waiver"],
                ["4.00", "50%"],
                ["3.90 to 3.99", "30%"],
                ["3.80 to 3.89", "15%"],
            ],
            "The student must take at least 12 credits in the semester.",
            "# Siblings",
            "When two siblings study at the same time, the younger gets a 20% waiver. It "
            "cannot be added to a merit scholarship.",
        ],
    )
    docx(
        DOCS / "teachers/exam-duty.docx",
        "Exam Duty for Teachers",
        [
            "# Honorarium",
            "The honorarium is 600 taka for each exam duty of 3 hours.",
            "# Question papers",
            "Question papers go to the exam office in a sealed envelope 7 days before the "
            "exam. They are never sent by email.",
            "# Marks",
            "Marks must be in the portal within 10 days after the exam.",
        ],
    )
    docx(
        DOCS / "staff/leave-policy.docx",
        "Leave Policy for Staff",
        [
            "# Casual leave",
            "Every employee has 10 days of casual leave in a year. It cannot be carried to "
            "the next year.",
            "# Maternity leave",
            "Maternity leave is 6 months with full pay.",
        ],
    )


if __name__ == "__main__":
    main()
