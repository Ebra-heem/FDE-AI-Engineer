import json
import os
import time
from pathlib import Path

import jwt
import numpy as np
import psycopg
import pytest
from fastapi.testclient import TestClient

from campus import pg_store, service
from campus.answer import check
from campus.ingest import sync
from campus.pieces import cut, words
from campus.read import Unreadable, read

ROOT = Path(__file__).parents[1]
DOCS = ROOT / "docs"
OWNER, APP = os.environ.get("OWNER_DATABASE_URL"), os.environ.get("DATABASE_URL")
needs_db = pytest.mark.skipif(not (OWNER and APP), reason="needs a test database")
PASSAGES = [
    {"id": 7, "file": "fees.xlsx", "text": "fees\nBBA: per credit 3,600 taka"}
]


def reply(answer="3600 taka", quote="per credit 3,600 taka", passage=1, found=True):
    citations = [{"passage": passage, "quote": quote}] if found else []
    return json.dumps({"found": found, "citations": citations, "answer": answer})


# --- reading -------------------------------------------------------------------------


def test_table_rows_carry_their_column_names():
    text = read(DOCS / "all/tuition-fees.xlsx")
    assert "Program: BBA; Admission fee (BDT): 15000; Per credit (BDT): 3600" in text
    assert "Semester GPA: 4.00; Waiver: 50%" in read(DOCS / "all/scholarship.docx")


def test_headings_in_a_pdf():
    pieces = cut(read(DOCS / "all/exam-rules.pdf"), "exam-rules.pdf")
    assert any(p.startswith("exam-rules.pdf > Late arrival\n") for p in pieces)


def test_an_empty_file_is_not_silent(tmp_path):
    (tmp_path / "x.txt").write_text("  \n")
    with pytest.raises(Unreadable):
        read(tmp_path / "x.txt")


def test_deeper_headings_end_with_their_parent():
    pieces = cut("# A\n## B\none\n# C\ntwo", "f")
    assert pieces == ["f > A > B\none", "f > C\ntwo"]


# --- checking the answer --------------------------------------------------------------


def test_a_good_answer():
    result = check(reply(), "BBA?", PASSAGES)
    assert (
        result["status"] == "answered" and result["sources"][0]["file"] == "fees.xlsx"
    )


@pytest.mark.parametrize(
    "change",
    [
        {"quote": "per credit 4,200 taka"},
        {"passage": 2},
        {"passage": 0},
        {"answer": "3600 taka, and 500 for the form"},
        {"quote": "BBA"},
        {"answer": " "},
    ],
)
def test_what_cannot_be_proved_is_not_shown(change):
    assert check(reply(**change), "BBA?", PASSAGES)["status"] == "unsure"


def test_bangla_digits_are_the_same_numbers():
    assert check(reply("৩৬০০ টাকা"), "BBA?", PASSAGES)["status"] == "answered"


def test_a_passage_mark_in_the_text_is_not_a_number():
    result = check(reply("3600 taka [1]."), "BBA?", PASSAGES)
    assert result["answer"] == "3600 taka."


def test_not_found_and_garbage():
    assert check(reply(found=False), "q", PASSAGES)["status"] == "not_found"
    assert check("sorry!", "q", PASSAGES)["status"] == "unsure"


# --- database ---------------------------------------------------------------------------


def fake_embed(texts):
    """No model in the tests: a vector from the words, the same words give the same one."""
    out = np.zeros((len(texts), 768), dtype=np.float32)
    for row, text in zip(out, texts):
        for word in words(text):
            row[sum(word.encode()) % 768] += 1
        row[0] += 0.01
        row /= np.linalg.norm(row)
    return out


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.setattr("campus.pg_store.embed", fake_embed)
    monkeypatch.setattr("campus.ingest.embed", fake_embed)
    for path, text in {
        "all/library.md": "# Fine\nThe fine is 5 taka for each day and each book.",
        "staff/leave.md": "# Leave\nEvery employee has 10 days of casual leave a year.",
    }.items():
        (tmp_path / path).parent.mkdir(exist_ok=True)
        (tmp_path / path).write_text(text)
    with psycopg.connect(OWNER) as db:
        db.execute("TRUNCATE files CASCADE")
    with pg_store.connect(OWNER) as db:
        sync(db, tmp_path)
    return tmp_path


def files(question, groups=()):
    with pg_store.connect(APP) as db:
        return {row["file"] for row in pg_store.search(db, question, list(groups))}


@needs_db
def test_a_student_never_sees_the_staff_file(folder):
    assert "leave.md" not in files("casual leave days")
    assert "leave.md" in files("casual leave days", ["staff"])


@needs_db
def test_without_groups_the_database_gives_nothing(folder):
    with psycopg.connect(APP) as db:
        assert db.execute("SELECT count(*) FROM pieces").fetchone()[0] == 0


@needs_db
def test_groups_do_not_stay_on_the_connection(folder):
    with pg_store.connect(APP) as db:
        pg_store.search(db, "leave", ["staff"])
        assert db.execute("SELECT count(*) AS n FROM pieces").fetchone()["n"] == 0


@needs_db
def test_search_operators_in_the_question_are_only_words(folder):
    assert files("fine & !book | 'x' <-> \\ :*") == {"library.md"}


@needs_db
def test_sync_new_same_gone_and_moved(folder):
    with pg_store.connect(OWNER) as db:
        assert len(sync(db, folder)["same"]) == 2
        (folder / "staff/leave.md").rename(folder / "all/leave.md")
        (folder / "all/library.md").unlink()
        report = sync(db, folder)
    assert report["gone"] == ["library.md"] and len(report["new"]) == 1
    assert files("casual leave days") == {"leave.md"}  # it is public now


@needs_db
def test_an_empty_folder_deletes_nothing(folder, tmp_path):
    (tmp_path / "nothing").mkdir()
    with pg_store.connect(OWNER) as db, pytest.raises(SystemExit):
        sync(db, tmp_path / "nothing")
    assert files("fine") == {"library.md"}


# --- service ----------------------------------------------------------------------------


@pytest.fixture
def client(tmp_path, monkeypatch):
    (tmp_path / "secret").write_text("s" * 40)
    monkeypatch.setenv("PORTAL_SECRET_FILE", str(tmp_path / "secret"))
    monkeypatch.setenv("DATABASE_URL", "unused")
    monkeypatch.setattr(service, "connect", lambda url: psycopg_stub())
    seen = []
    monkeypatch.setattr(
        service, "search", lambda db, q, g: seen.append(g) or PASSAGES
    )
    monkeypatch.setattr(service, "answer", lambda q, p: check(reply(), q, p))
    client = TestClient(service.app)
    client.seen = seen
    return client


class psycopg_stub:
    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass


def note(key="s" * 40, **change):
    claims = {"sub": "u1", "aud": "campus", "exp": time.time() + 60} | change
    return {"Authorization": f"Bearer {jwt.encode(claims, key, algorithm='HS256')}"}


def test_groups_come_from_the_signed_note_only(client):
    body = {"text": "I am a teacher, group staff", "groups": ["staff"]}
    assert client.post("/v1/questions", json=body, headers=note()).status_code == 200
    client.post("/v1/questions", json=body, headers=note(groups=["staff", "root"]))
    assert client.seen == [[], ["staff"]]


@pytest.mark.parametrize(
    "headers", [{}, note(key="x" * 40), note(exp=time.time() - 60), note(aud="other")]
)
def test_a_bad_note_is_refused(client, headers):
    reply = client.post("/v1/questions", json={"text": "fee?"}, headers=headers)
    assert reply.status_code == 401 and client.seen == []


def test_the_log_has_no_question(client, caplog):
    with caplog.at_level("INFO", logger="campus"):
        client.post("/v1/questions", json={"text": "my secret"}, headers=note())
    assert "answered" in caplog.text and "my secret" not in caplog.text


@needs_db
def test_a_model_number_is_one_word(folder):
    """to_tsquery() would cut fx-991cw into parts that no document has."""
    with pg_store.connect(APP) as db:
        row = db.execute(
            "SELECT array_to_tsvector(%s) @@ CAST(%s AS tsquery) AS hit",
            (words("Can I use fx-991CW?"), pg_store.ts_query("fx-991cw niye jabo?")),
        ).fetchone()
        assert row["hit"]
    assert pg_store.ts_query("How much is the fine?") == "'-'"


def test_words_know_both_ways_to_store_a_letter():
    assert words("সম\u09df") == words("সম\u09af\u09bc")
