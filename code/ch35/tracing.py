"""One line in a file for every step of a request. JSON Lines, append only.

The same steps are OpenTelemetry spans; without telemetry.start() they go nowhere.
"""

import json
import os
import re
import secrets
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from opentelemetry import trace as otel

LOG = Path(os.environ.get("TRACE_FILE", "trace.jsonl"))
TEXTS = os.environ.get("TEXT_FILE")  # question and answer; leave unset to keep none
TRACER = otel.get_tracer("desk")
GOOD_ID = re.compile(r"[A-Za-z0-9-]{8,40}")


def write(path: Path, record: dict) -> None:
    line = json.dumps(record, ensure_ascii=False) + "\n"
    with open(path, "a", encoding="utf-8") as file:
        file.write(line)


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


# The names that OpenTelemetry has agreed on for model calls, still in development
NAMES = {
    "model": "gen_ai.request.model",
    "in": "gen_ai.usage.input_tokens",
    "out": "gen_ai.usage.output_tokens",
}


class Trace:
    """`rid` comes from the caller when there is one, so that both logs join."""

    def __init__(self, rid: str = "", **about):
        # A stranger must not be able to write what he likes into our log
        self.rid = rid if GOOD_ID.fullmatch(rid) else "r-" + secrets.token_hex(5)
        self.about = about  # the same on every line: app and prompt version

    @contextmanager
    def step(self, name: str):
        """`with trace.step("search") as note:` then put facts into `note`."""
        note: dict = {}
        started = time.monotonic()
        # By default a span also keeps the text of the error; we do that part ourselves
        quiet = {"record_exception": False, "set_status_on_exception": False}
        with TRACER.start_as_current_span(name, **quiet) as span:
            try:
                yield note
            except Exception as err:
                note["error"] = type(err).__name__  # not str(err): it may hold data
                span.set_status(otel.StatusCode.ERROR)
                raise
            finally:
                ms = round((time.monotonic() - started) * 1000)
                line = {"at": now(), "rid": self.rid, "step": name, "ms": ms}
                write(LOG, line | self.about | note)
                for key, value in ({"rid": self.rid} | note).items():
                    plain = isinstance(value, (str, int, float, bool))
                    span.set_attribute(
                        NAMES.get(key, f"desk.{key}"),
                        value if plain else json.dumps(value),
                    )

    def texts(self, question: str, answer: str) -> None:
        """People write private things here. Other file, other readers, shorter life."""
        if TEXTS:
            record = {"at": now(), "rid": self.rid, "question": question}
            write(Path(TEXTS), record | {"answer": answer})
