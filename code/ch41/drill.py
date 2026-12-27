"""Break it on purpose, repair it with the runbook commands, and count what users saw.

Works in a temporary folder with a stand-in for the model. Never run it on production.
Usage: python drill.py
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).parent
APP, MODEL = 8141, 8142
URL = f"http://127.0.0.1:{APP}"


class StandIn(BaseHTTPRequestHandler):
    """Answers like a model API. Says 404 for a model name it does not know."""

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        time.sleep(0.02)
        known = body["model"] == "gemma4-e4b"
        reply = {
            "id": "x", "object": "chat.completion", "created": 0, "model": body["model"],
            "choices": [{"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": "Call 2290."}}],
        } if known else {"error": {"message": "no such model"}}  # fmt: skip
        data = json.dumps(reply).encode()
        self.send_response(200 if known else 404)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


class Users(threading.Thread):
    """100 people, one question after the other."""

    def __init__(self, token: str):
        super().__init__(daemon=True)
        self.token, self.seen, self.running = token, [], True

    def run(self):
        number = 0
        while self.running:
            user = f"user-{number % 100}"
            body = json.dumps({"user": user, "text": "password valid?"}).encode()
            request = urllib.request.Request(
                f"{URL}/v1/answer",
                body,
                {
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.token}",
                },
            )
            try:
                code = urllib.request.urlopen(request, timeout=10).status
            except urllib.error.HTTPError as err:
                code = err.code
            except OSError:
                code = 0
            self.seen.append((user, code))
            number += 1

    def report(self) -> str:
        """What happened since the last report."""
        rows, self.seen = self.seen, []
        failed = [user for user, code in rows if code != 200]
        return f"{len(failed)} of {len(rows)} failed, {len(set(failed))} people"


def main() -> None:
    home = Path(tempfile.mkdtemp())
    shutil.copytree(HERE / "versions", home / "versions")
    shutil.copy(HERE / "handbook.md", home)
    (home / "tokens.txt").write_text("first-token")
    (home / "release.json").write_text(
        json.dumps(
            {"stable": "v12", "next": "v12", "share": 0, "since": "2026-01-01"}
        )
    )
    env = os.environ | {
        "HOME_DIR": str(home), "URL": URL, "OPENAI_API_KEY": "x",
        "OPENAI_BASE_URL": f"http://127.0.0.1:{MODEL}/v1",
    }  # fmt: skip

    def ops(*args: str) -> str:
        done = subprocess.run(
            [sys.executable, HERE / "ops.py", *args],
            env=env, capture_output=True, text=True,
        )  # fmt: skip
        text = (done.stdout or done.stderr).strip().replace(str(home), "HOME")
        print(f"$ python ops.py {' '.join(args).replace(str(home), 'HOME')}\n{text}")
        return text

    ops("rebuild")
    ops("backup")
    model = ThreadingHTTPServer(("127.0.0.1", MODEL), StandIn)
    threading.Thread(target=model.serve_forever, daemon=True).start()
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app:app", "--port", str(APP)],
        cwd=HERE, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )  # fmt: skip
    users = Users("first-token")
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(f"{URL}/readyz")
                break
            except OSError:
                time.sleep(0.1)
        users.start()
        time.sleep(2)
        print("calm:", users.report())

        print("\n1. A bad version goes to 10% of the people")
        ops("release", "v14-bad", "10")
        for _ in range(30):
            time.sleep(1)
            if "ROLL BACK" in ops("canary"):
                break
        ops("rollback")
        print("users saw:", users.report())
        time.sleep(1)
        print("after:", users.report())

        print("\n2. The index is damaged")
        (home / "index.db").write_bytes(b"this is not a database")
        time.sleep(1)
        ops("status")
        copy = sorted((home / "backups").glob("*.db"))[-1]
        ops("restore", str(copy))
        print("users saw:", users.report())
        time.sleep(1)
        print("after:", users.report())

        print("\n3. A new token while people work")
        ops("new-token")
        time.sleep(1)
        users.token = (home / "tokens.txt").read_text().split()[-1]
        time.sleep(1)
        ops("drop-old-token")
        time.sleep(1)
        print("users saw:", users.report())
    finally:
        users.running = False
        server.terminate()
        server.wait()
        model.shutdown()
        shutil.rmtree(home)


if __name__ == "__main__":
    main()
