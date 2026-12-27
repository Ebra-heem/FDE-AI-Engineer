import os
import sqlite3

import numpy as np
import pytest

import make_company as company
from sources import Document, all_sources
from sync import collect, connect, fault, rollback, run

pytestmark = pytest.mark.skipif(
    "TEST_DATABASE_URL" not in os.environ, reason="needs PostgreSQL"
)


class CountingEmbedder:
    name = "test"

    def __init__(self):
        self.texts = 0

    def embed(self, texts):
        self.texts += len(texts)
        return np.ones((len(texts), 768), dtype=np.float32)


class World:
    def __init__(self, root):
        self.root, self.db, self.embedder = root, connect(), CountingEmbedder()
        self.db.execute("TRUNCATE builds, chunks, vectors CASCADE")
        company.make(root)

    def sync(self, **options):
        return run(self.db, all_sources(self.root), self.embedder, **options)

    def live(self, doc_id):
        return self.db.execute(
            "SELECT string_agg(body, ' '), min(acl) FROM live_chunks WHERE doc_id = %s",
            (doc_id,),
        ).fetchone()

    def count(self):
        return self.db.execute("SELECT count(*) FROM live_chunks").fetchone()[0]


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", os.environ["TEST_DATABASE_URL"])
    found = World(tmp_path)
    yield found
    found.db.close()


def test_running_twice_changes_nothing_and_costs_nothing(world):
    world.sync()
    before = world.count(), world.embedder.texts
    report = world.sync()
    assert (world.count(), world.embedder.texts) == before
    assert report["changes"]["new"] == report["changes"]["text_changed"] == 0


def test_edit_deletion_and_access_all_arrive(world):
    world.sync()
    company.write_policy(
        world.root, "library.md", "Library", "নতুন নিয়ম আসছে।", ["staff"]
    )
    (world.root / "policies" / "hostel.md").unlink()
    report = world.sync()
    assert world.live("library.md") == ("Library\nনতুন নিয়ম আসছে।", ["staff"])
    assert world.live("hostel.md") == (None, None)
    assert report["changes"]["access_changed"] == ["policies/library.md"]


def break_folder(root):
    for file in (root / "policies").glob("**/*.md"):
        file.unlink()


def break_header(root):
    company.write_fees(root, header=("code", "name", "total", "due"))


def break_half(root):
    company.write_fees(root, rows=company.FEES[:3])


def break_age(root):
    os.utime(root / "fees.csv", (0, 0))


@pytest.mark.parametrize(
    "damage", [break_folder, break_header, break_half, break_age]
)
def test_damaged_source_never_replaces_the_live_index(world, damage):
    world.sync()
    before = world.count()
    damage(world.root)
    assert world.sync()["status"] == "rejected"
    assert world.count() == before


def test_new_restriction_arrives_even_when_another_source_is_broken(world):
    world.sync()
    company.set_access(world.root, "library.md", ["staff"])
    (world.root / "policies" / "hostel.md").unlink()
    break_header(world.root)
    report = world.sync()
    assert report["status"] == "rejected"
    assert report["access_applied"] == ["policies/hostel.md", "policies/library.md"]
    assert world.live("library.md")[1] == ["staff"]
    assert world.live("hostel.md") == (None, None)


def test_large_deletion_needs_a_person(world):
    world.sync()
    with sqlite3.connect(world.root / "notices.db") as notices:
        notices.execute("DELETE FROM notices WHERE id > 15")
    assert world.sync()["status"] == "rejected"
    assert world.sync(allow_shrink=["notices"])["status"] == "live"


def test_failure_while_writing_leaves_the_old_build_live(world, monkeypatch):
    world.sync()
    before = world.count()

    class Broken(CountingEmbedder):
        def embed(self, texts):
            raise RuntimeError("model is down")

    world.embedder = Broken()
    company.write_policy(
        world.root, "new.md", "New", "সম্পূর্ণ নতুন একটি নিয়ম।", ["everyone"]
    )
    with pytest.raises(RuntimeError):
        world.sync()
    assert world.count() == before


def test_two_syncs_cannot_run_together(world):
    with connect() as other:
        other.execute("SELECT pg_advisory_lock(240024)")
        with pytest.raises(RuntimeError, match="still running"):
            world.sync()


def test_rollback_brings_old_text_but_not_old_permissions(world):
    world.sync()
    company.write_policy(
        world.root, "library.md", "Library", "ভুল লেখা চলে এসেছে।", ["staff"]
    )
    world.sync()
    rollback(world.db)
    text, acl = world.live("library.md")
    assert "১৪ দিনের" in text and acl == ["staff"]


def test_fault_and_duplicates(world):
    good = Document("a", "A", "a long enough text", ("everyone",))
    assert fault(good) is None
    assert fault(Document("a", "A", " ", ("everyone",))) == "empty"
    assert fault(Document("a", "A", "bad \ufffd\ufffd letters", ("x",)))
    assert fault(Document("a", "A", "a long enough text", ())) == "no reader group"

    class Twice:
        name, max_age_hours = "twice", None

        def read(self):
            return [good, good]

        def as_of(self):
            return None

    docs, report = collect(Twice(), 0, False)
    assert len(docs) == 1 and report["left_out"] == {"a": "duplicate id"}
