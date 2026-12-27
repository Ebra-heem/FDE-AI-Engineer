"""Is the index fresh? Runs apart from the sync, so it notices when that never ran.

python health.py [MAX_HOURS]      exit code 1 means: wake somebody up
"""

import sys

from sync import connect


def health(db, max_hours: float = 26) -> tuple[bool, str]:
    live = db.execute(
        "SELECT id, extract(epoch FROM now() - finished_at) / 3600,"
        " (SELECT count(*) FROM chunks WHERE build_id = builds.id)"
        " FROM builds WHERE status = 'live'"
    ).fetchone()
    if live is None:
        return False, "BAD   there is no live index"
    build, age, pieces = live
    good = age <= max_hours
    lines = [
        f"{'OK   ' if good else 'BAD  '} live build {build}, {float(age):.1f} hours old,"
        f" {pieces} pieces"
    ]
    last = db.execute(
        "SELECT id, status, report FROM builds ORDER BY id DESC LIMIT 1"
    ).fetchone()
    if last[0] != build and last[1] != "old":
        good = False
        lines.append(f"BAD   newest build {last[0]} is {last[1]}")
        for name, found in ((last[2] or {}).get("sources") or {}).items():
            lines += [f"      {name}: {problem}" for problem in found["problems"]]
    return good, "\n".join(lines)


if __name__ == "__main__":
    ok, text = health(connect(), float(sys.argv[1]) if len(sys.argv) > 1 else 26)
    print(text)
    sys.exit(0 if ok else 1)
