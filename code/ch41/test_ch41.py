import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app as service
import ops

HERE = Path(__file__).parent


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    for module in (service, ops):
        monkeypatch.setattr(module, "HOME", tmp_path)
    (tmp_path / "versions").mkdir()
    for name in ("v12", "v13"):
        text = json.dumps({"model": "m", "prompt": "p"})
        (tmp_path / "versions" / f"{name}.json").write_text(text)
    (tmp_path / "handbook.md").write_text("# Password\n90 days\n# VPN\nError 809")
    (tmp_path / "tokens.txt").write_text("old")
    release = {"stable": "v12", "next": "v12", "share": 0, "since": "2026-01-01"}
    (tmp_path / "release.json").write_text(json.dumps(release))
    ops.rebuild()
    return tmp_path


def share_of(version: str) -> int:
    return sum(service.version_for(f"user-{n}") == version for n in range(1000))


def test_ten_percent_and_the_same_people_stay_when_it_grows():
    ops.release("v13", "10")
    first = {n for n in range(1000) if service.version_for(f"user-{n}") == "v13"}
    ops.release("v13", "50")
    assert 70 < len(first) < 130
    assert all(service.version_for(f"user-{n}") == "v13" for n in first)


def test_rollback_and_finish():
    ops.release("v13", "50")
    with pytest.raises(SystemExit):
        ops.finish()
    ops.rollback()
    assert share_of("v13") == 0
    ops.release("v13", "100")
    ops.finish()
    assert share_of("v13") == 1000


def test_a_broken_version_is_not_released(home):
    (home / "versions" / "v14.json").write_text('{"model": "m"}')
    with pytest.raises(SystemExit, match="prompt"):
        ops.release("v14", "10")
    assert share_of("v12") == 1000


@pytest.mark.parametrize(
    "bad, total, word", [(0, 20, "WAIT"), (6, 8, "ROLL BACK"), (1, 60, "read 20")]
)
def test_canary(home, bad, total, word):
    ops.release("v13", "10")
    for n in range(total):
        service.log(version="v13", result="error" if n < bad else "ok", ms=1)
    for _ in range(100):
        service.log(version="v12", result="ok", ms=1)
    assert word in ops.canary()


def test_damage_is_seen_by_ready_and_repaired_by_restore(home):
    client = TestClient(service.app)
    copy = re.search(r"\S+\.db", ops.backup())[0]
    (home / "index.db").write_bytes(b"junk junk junk")
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 503
    with pytest.raises(ops.sqlite3.DatabaseError):
        ops.backup()  # never copy the damage
    ops.restore(copy)
    assert client.get("/readyz").status_code == 200
    assert list(home.glob("index.damaged-*"))


def test_both_tokens_work_until_the_old_one_is_dropped(home):
    ops.new_token()
    old, new = (home / "tokens.txt").read_text().split()
    service.check_token(f"Bearer {old}")
    service.check_token(f"Bearer {new}")
    ops.drop_old_token()
    service.check_token(f"Bearer {new}")
    with pytest.raises(service.HTTPException):
        service.check_token(f"Bearer {old}")


def test_the_runbook_knows_every_command_and_no_other():
    text = (HERE / "RUNBOOK.md").read_text("utf-8")
    assert set(re.findall(r"python ops\.py ([\w-]+)", text)) == set(ops.COMMANDS)
