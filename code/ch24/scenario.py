"""Break the customer's systems one by one and print what the job says about it."""

import json
import os
import shutil
import sqlite3
import sys
import time
from pathlib import Path

import make_company as company
from embedder import from_environment
from health import health
from sources import all_sources
from sync import connect, run

root = Path(sys.argv[1])
shutil.rmtree(root, ignore_errors=True)
company.make(root)
db, embedder = connect(), from_environment()
db.execute("TRUNCATE builds, chunks, vectors RESTART IDENTITY CASCADE")


def night(title: str, **options) -> None:
    started = time.monotonic()
    report = run(db, all_sources(root), embedder, **options)
    spent = time.monotonic() - started
    print(f"\n== {title}")
    problems = [
        f"{name}: {problem}"
        for name, found in report["sources"].items()
        for problem in found["problems"]
    ]
    print(f"build {report['build']} {report['status']}, {spent:.1f} s")
    if problems:
        print("\n".join(problems))
        print("applied anyway:", report["access_applied"] or "nothing")
    else:
        print(f"embedded {report['embedded']} of {report['pieces']} pieces")
        print(json.dumps(report["changes"], ensure_ascii=False))
    left_out = {
        n: f["left_out"] for n, f in report["sources"].items() if f.get("left_out")
    }
    if left_out:
        print("left out:", left_out)
    print(health(db)[1])


night("first night")
night("nothing changed")

title, body, acl = company.POLICIES["late-fee.md"]
company.write_policy(root, "late-fee.md", title, body.replace("৫০০", "৮০০"), acl)
company.set_access(root, "transport.md", ["staff"])
(root / "policies" / "hostel.md").unlink()
night("one edit, one deletion, one change of access")

shutil.move(root / "policies", root / "away")
(root / "policies").mkdir()
shutil.copy(root / "away" / "_access.json", root / "policies")
night("the shared folder is mounted but empty")
shutil.rmtree(root / "policies")
night("the shared folder is gone")
shutil.move(root / "away", root / "policies")

company.write_fees(root, header=("code", "name", "total", "due"))
night("a column of the export got a new name")
company.write_fees(root, rows=company.FEES[:3])
night("the export stopped halfway")
company.write_fees(root)
old = time.time() - 80 * 3600
os.utime(root / "fees.csv", (old, old))
company.set_access(root, "scholarship.md", ["staff"])
night("the export job died three days ago, and a policy became private")
company.write_fees(root)

with sqlite3.connect(root / "notices.db") as notices:
    notices.execute("UPDATE notices SET body = '' WHERE id = 7")
    notices.execute("DELETE FROM notices WHERE id > 15")
night("half of the notices were deleted on purpose")
night("the same, after a person agreed", allow_shrink=["notices"])
