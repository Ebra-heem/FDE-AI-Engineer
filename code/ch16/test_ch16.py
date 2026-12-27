import shutil
from pathlib import Path

import pytest

from chunker import make_chunks, split_long
from clean import (drop_running_lines, looks_damaged, looks_legacy, normalize, unwrap)
from load import load
from readers import Part, Unreadable, read, row_sentence

SAMPLES = Path(__file__).with_name("samples")
PARTS = [Part("heading", "2. Fees"), Part("text", "2.1 Pay before the first class.", 1),
         Part("text", "2.2 Late payment costs 200 taka.", 2),
         Part("heading", "3. Rooms"), Part("text", "3.1 Rooms close at ten.", 2)]


def test_two_spellings_of_the_same_letter_become_one():
    assert "\u09df" != "\u09af\u09bc"
    assert normalize("\u09df") == normalize("\u09af\u09bc")
    assert normalize("\u09c7\u09be") == normalize("\u09cb")
    assert normalize("a\u200b\u00a0 b\ufeff") == "a b"


def test_joiner_that_bangla_needs_is_kept():
    assert "\u200c" in normalize("র\u200c্যাগিং")


def test_legacy_font_is_recognised_and_english_is_not():
    assert looks_legacy("Avgvi †mvbvi evsjv")
    assert not looks_legacy("The library is open daily. © 2026")
    assert not looks_legacy("আমার সোনার বাংলা †")


def test_damaged_bangla_is_recognised():
    assert looks_damaged("মিভাগী$য় প্রধান অনা)মি পাবে না")
    assert not looks_damaged("বিভাগীয় প্রধান অনুমতি দেবেন না")


def test_running_lines_go_and_body_lines_stay():
    pages = [["Rules 2026", f"body {word}", f"Page {n} of 3"]
             for n, word in enumerate(["one", "two", "three"], 1)]
    assert drop_running_lines(pages) == [["body one"], ["body two"], ["body three"]]
    assert drop_running_lines(pages[:2]) == pages[:2]


def test_unwrap_joins_a_clause_and_keeps_headings_apart():
    lines = ["2. Fees", "2.1 Pay before the", "first class.", "Late payment costs more.",
             "2.2 Next clause."]
    assert unwrap(lines) == ["2. Fees", "2.1 Pay before the first class. Late payment costs more.",
                             "2.2 Next clause."]


def test_row_can_stand_alone():
    assert row_sentence(["Department", "Degree", "Fee"], ["CSE", "", "5500"]) \
        == "Department CSE: Fee 5500."


def test_chunk_carries_heading_source_and_page():
    chunks = make_chunks(PARTS, "fees.pdf", "Fee Rules")
    assert [c.id for c in chunks] == ["fees-001", "fees-002", "fees-003"]
    assert chunks[1].text == "Fee Rules > 2. Fees\n2.2 Late payment costs 200 taka."
    assert (chunks[1].source, chunks[1].page) == ("fees.pdf", 2)


def test_merging_never_crosses_a_section():
    chunks = make_chunks(PARTS, "fees.pdf", "Fee Rules", target=10_000)
    assert [c.section for c in chunks] == ["2. Fees", "3. Rooms"]


def test_long_text_is_cut_only_between_sentences():
    text = "প্রথম বাক্য এখানে। দ্বিতীয় বাক্য এখানে। তৃতীয়।"
    pieces = split_long(text, 30)
    assert " ".join(pieces) == text and len(pieces) > 1
    assert all(piece.endswith("।") for piece in pieces)


def test_word_table_and_pdf_pages():
    rows = [part.text for part in read(SAMPLES / "rules.docx").parts if part.kind == "row"]
    assert rows[1].startswith("দপ্তর কল্যাণ তহবিল: কক্ষ বি-১১০")
    library = read(SAMPLES / "library.pdf").parts
    assert not any("Library Rules 2026" in part.text for part in library)  # running header
    lost = next(part for part in library if part.text.startswith("3.2"))
    assert lost.page == 2 and lost.text.endswith("two booksellers.")


def test_spreadsheet_reports_missing_results():
    content = read(SAMPLES / "fees.xlsx")
    assert "Per credit (taka) 5500" in content.parts[1].text
    assert "6 formulas have no saved result" in content.warnings[0]


@pytest.mark.parametrize("name, reason", [("scan.pdf", "scan"), ("old_notice.docx", "old Bangla")])
def test_unusable_files_say_why(name, reason):
    with pytest.raises(Unreadable, match=reason):
        read(SAMPLES / name)


def test_bad_text_layer_is_never_loaded(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None)  # no pdftotext on this computer
    with pytest.raises(Unreadable, match="damaged"):
        read(SAMPLES / "rules_print.pdf")


def test_one_bad_file_fails_the_load_but_not_the_others(tmp_path):
    shutil.copy(SAMPLES / "fees.xlsx", tmp_path)
    (tmp_path / "broken.pdf").write_bytes(b"not a pdf")
    (tmp_path / "manifest.csv").write_text(
        "file,title,department\nfees.xlsx,Fees,ALL\nbroken.pdf,Broken,ALL\n", encoding="utf-8")
    chunks, report, healthy = load(tmp_path)
    assert len(chunks) == 6 and not healthy
    assert report[1][2].startswith("FAILED")
