"""Run the tests of every chapter and every project, each in its own process.

Usage:
  python run_tests.py                 everything (projects are tested with their solutions)
  python run_tests.py ch07 03         only these chapters or projects

Database tests run when TEST_DATABASE_URL and TEST_REDIS_URL are set, otherwise they are skipped.
The tests of chapter 33 empty the Redis database in TEST_REDIS_URL, so use a test database such as /15.
The CI file .github/workflows/tests.yml shows every variable.
Chapters 30 and 38 need PyTorch and are skipped until you install their own requirements.txt.
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from importlib.util import find_spec
from pathlib import Path

ROOT = Path(__file__).parent
IMPORTS = {  # the chapters whose code this chapter uses, as in its "export PYTHONPATH" line
    "ch12": "ch06 ch11", "ch15": "ch14 ch06", "ch17": "ch14 ch16 ch06",
    "ch18": "ch17 ch16 ch15 ch14 ch06", "ch19": "ch18 ch17 ch16 ch15 ch14 ch06",
    "ch20": "ch06", "ch21": "ch06", "ch24": "ch14", "ch25": "ch06", "ch26": "ch06 ch25",
    "ch27": "ch25", "ch28": "ch06 ch25 ch26", "ch29": "ch25 ch17 ch16 ch13 ch06",
}
DATABASE = {"ch10", "ch12", "ch14", "ch19", "ch24", "ch33", "ch34", "ch42", "ch43"}  # they share PostgreSQL or Redis: one at a time
# These chapters read the names on the left. The tests of 42 empty its tables, so it only ever gets test databases
RENAMED = {
    "ch42": {"OWNER_DATABASE_URL": "TEST_OWNER_DATABASE_URL", "DATABASE_URL": "TEST_APP_DATABASE_URL"},
    "ch43": {"REDIS_URL": "TEST_REDIS_URL"},
}
LARGE = {"ch30": ["torch", "transformers"], "ch38": ["sentence_transformers"]}  # not in requirements-test.txt


def load_schema(url: str, path: Path) -> None:
    import psycopg
    with psycopg.connect(url) as connection:
        connection.execute(path.read_text(encoding="utf-8"))


def run(folder: Path) -> tuple[str, bool, str]:
    name = folder.name
    missing = [module for module in LARGE.get(name, []) if find_spec(module) is None]
    if missing:
        return name, True, f"skipped: needs {' and '.join(missing)}, see code/{name}/requirements.txt"
    paths = [str(ROOT / "code" / other) for other in IMPORTS.get(name, "").split()]
    env = os.environ | {"PYTHONPATH": os.pathsep.join(paths), "SOLUTION": "1"}
    for theirs, ours in RENAMED.get(name, {}).items():
        env.pop(theirs, None)
        if os.environ.get(ours):
            env[theirs] = os.environ[ours]
    if name == "ch42" and "OWNER_DATABASE_URL" in env:
        load_schema(env["OWNER_DATABASE_URL"], folder / "schema.sql")
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"],
                          cwd=folder, env=env, capture_output=True, text=True, encoding="utf-8")
    return name, done.returncode == 0, (done.stdout + done.stderr).strip()


def main(wanted: list[str]) -> int:
    folders = sorted(p for p in [*ROOT.glob("code/ch*"), *ROOT.glob("projects/[0-9]*")] if p.is_dir())
    if wanted:
        folders = [p for p in folders if any(p.name.startswith(w) for w in wanted)]
    if not folders:
        print("nothing matches", wanted)
        return 2
    one_by_one = [p for p in folders if p.name in DATABASE]
    failed = []
    with ThreadPoolExecutor(max_workers=os.cpu_count()) as pool:
        chain = pool.submit(lambda: [run(p) for p in one_by_one])
        results = list(pool.map(run, [p for p in folders if p.name not in DATABASE])) + chain.result()
    for name, ok, output in sorted(results):
        summary = output.splitlines()[-1] if output else "no output"
        state = "FAIL" if not ok else "skip" if output.startswith("skipped:") else "ok  "
        print(f"{state} {name:20} {re.sub('=+', '', summary).strip()}")
        if not ok:
            failed.append(name)
            print(output)
    skipped = sum(output.startswith("skipped:") for _, _, output in results)
    print(f"\n{len(results) - len(failed) - skipped} of {len(results)} folders pass, {skipped} skipped")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
