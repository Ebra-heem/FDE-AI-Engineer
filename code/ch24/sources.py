"""One small reader for each customer system. All of them return Documents."""

import csv
import json
import sqlite3
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True)
class Document:
    id: str  # stable: the same document has the same id tomorrow
    title: str
    body: str
    acl: tuple[str, ...]  # groups that may read it


def file_time(path: Path) -> datetime:
    return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)


class Folder:
    """Markdown files, with the allowed groups of each file in _access.json."""

    name = "policies"
    max_age_hours = None  # policies may stay unchanged for a year

    def __init__(self, path: Path):
        self.path = path

    def read(self) -> Iterator[Document]:
        access = json.loads((self.path / "_access.json").read_text(encoding="utf-8"))
        for file in sorted(self.path.glob("**/*.md")):
            name = file.relative_to(self.path).as_posix()
            title, _, body = file.read_text(encoding="utf-8").partition("\n")
            yield Document(name, title.lstrip("# "), body, tuple(access[name]))

    def as_of(self) -> datetime | None:
        return None


class FeeExport:
    """A CSV file that the accounts system writes every night."""

    name = "fees"
    max_age_hours = 30
    columns = {"code", "name", "amount", "due"}

    def __init__(self, path: Path):
        self.path = path

    def read(self) -> Iterator[Document]:
        with self.path.open(encoding="utf-8-sig", newline="") as file:
            rows = csv.DictReader(file)
            if missing := self.columns - set(rows.fieldnames or []):
                raise ValueError(f"columns missing: {', '.join(sorted(missing))}")
            for row in rows:
                body = (
                    f"{row['name']}: {row['amount']} টাকা। শেষ তারিখ: {row['due']}।"
                )
                yield Document(row["code"], row["name"], body, ("everyone",))

    def as_of(self) -> datetime | None:
        return file_time(self.path)


class NoticeTable:
    """Published notices in the customer's database. SQLite stands in for MySQL."""

    name = "notices"
    max_age_hours = None

    def __init__(self, path: Path):
        self.path = path

    def read(self) -> Iterator[Document]:
        with sqlite3.connect(f"file:{self.path}?mode=ro", uri=True) as db:
            for id_, title, body, audience in db.execute(
                "SELECT id, title, body, audience FROM notices WHERE published = 1"
            ):
                yield Document(str(id_), title, body, tuple(audience.split(",")))

    def as_of(self) -> datetime | None:
        return None


def all_sources(root: Path) -> list:
    return [
        Folder(root / "policies"),
        FeeExport(root / "fees.csv"),
        NoticeTable(root / "notices.db"),
    ]
