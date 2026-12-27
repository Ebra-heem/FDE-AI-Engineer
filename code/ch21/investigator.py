"""An agent that can take many steps, stop loudly, wait for a person and continue later."""

import json
import logging
import sqlite3
import time
import uuid
from collections import Counter
from dataclasses import asdict, dataclass, field

import openai

from desk import Desk
from llm_client import LLMError, classify
from support import TODAY, as_text, pay_refund

log = logging.getLogger("investigator")
SYSTEM = f"""You investigate problems with orders for the support desk of Sodaghor, an online shop.
Today is {TODAY}. Work in this order: the order, then the parcel, then the rule for the problem.
Use only what the tools return; never guess a status or a date.
If the customer wants money back and the rule allows it, call request_refund.
Never promise a refund that a tool has not confirmed.
Finish with a short answer to the customer, in the language of the question."""
REPEATED = (
    "you already made this exact request and the result is above. Use it, try"
    " something else, or answer with what you know."
)


@dataclass(frozen=True)
class Limits:
    steps: int = 10
    tokens: int = 40_000
    seconds: float = 120
    same_call: int = 2  # how often one identical request may really run


@dataclass
class Run:
    """Everything needed to continue after a pause or a crash. Plain data, stored as JSON."""

    run_id: str
    customer_id: str
    messages: list[dict]
    status: str = "running"  # running, waiting, answered or stopped
    answer: str = ""
    stopped_by: str = ""
    steps: int = 0
    tokens: int = 0
    seconds: float = (
        0.0  # working time only, not the hours spent waiting for a person
    )
    calls: list[str] = field(default_factory=list)
    waiting: list[dict] = field(
        default_factory=list
    )  # tool calls that need a yes or no


class Runs:
    """Checkpoints: the newest state of every run."""

    def __init__(self, db: sqlite3.Connection):
        self.db = db
        db.execute(
            "CREATE TABLE IF NOT EXISTS runs (run_id TEXT PRIMARY KEY, status TEXT,"
            " state TEXT, saved_at TEXT DEFAULT CURRENT_TIMESTAMP)"
        )

    def save(self, run: Run) -> None:
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO runs (run_id, status, state) VALUES (?,"
                " ?, ?)",
                (run.run_id, run.status, json.dumps(asdict(run), ensure_ascii=False)),
            )

    def load(self, run_id: str) -> Run:
        row = self.db.execute(
            "SELECT state FROM runs WHERE run_id = ?", (run_id,)
        ).fetchone()
        if row is None:
            raise KeyError(run_id)
        return Run(**json.loads(row[0]))


def start(customer_id: str, question: str, system: str = SYSTEM) -> Run:
    return Run(
        uuid.uuid4().hex[:12],
        customer_id,
        [
            {"role": "system", "content": system},
            {"role": "user", "content": question},
        ],
    )


def over_limit(run: Run, limits: Limits) -> str:
    for name in ("steps", "tokens", "seconds"):
        if getattr(run, name) >= getattr(limits, name):
            return name
    return ""


def advance(
    client: openai.OpenAI,
    model: str,
    run: Run,
    desk: Desk,
    runs: Runs,
    limits: Limits = Limits(),
) -> Run:
    """Work until there is an answer, a limit, or something only a person may decide."""
    if run.customer_id != desk.customer_id:
        raise PermissionError("this run belongs to another customer")
    while run.status == "running":
        if reason := over_limit(run, limits):
            run.status, run.stopped_by = "stopped", reason
            break
        started = time.monotonic()
        step(client, model, run, desk, limits)
        run.seconds += time.monotonic() - started
        runs.save(run)  # after a crash we lose at most one step
    runs.save(run)
    log.info(
        "run=%s status=%s stopped_by=%s steps=%d tools=%d tokens=%d seconds=%.1f",
        run.run_id,
        run.status,
        run.stopped_by,
        run.steps,
        len(run.calls),
        run.tokens,
        run.seconds,
    )
    return run


def step(
    client: openai.OpenAI, model: str, run: Run, desk: Desk, limits: Limits
) -> None:
    """One model call, and the tools it asked for."""
    try:
        response = client.chat.completions.create(
            model=model,
            messages=run.messages,
            tools=desk.definitions(),
            max_completion_tokens=2000,
        )
    except openai.APIError as error:
        raise LLMError(classify(error), "model call failed") from error
    run.steps += 1
    run.tokens += response.usage.total_tokens if response.usage else 0
    choice = response.choices[0]
    calls = choice.message.tool_calls or []
    if choice.finish_reason not in ("stop", "tool_calls"):
        run.status, run.stopped_by = "stopped", choice.finish_reason
        return
    if not calls:
        run.answer = (choice.message.content or "").strip()
        run.status, run.stopped_by = (
            ("answered", "") if run.answer else ("stopped", "empty")
        )
        return
    run.messages.append(choice.message.model_dump(exclude_none=True))
    seen = Counter(run.calls)
    for call in calls:
        name, arguments = call.function.name, call.function.arguments
        key = f"{name} {normal(arguments)}"
        result = (
            {"error": REPEATED}
            if seen[key] >= limits.same_call
            else desk.run(name, arguments)
        )
        seen[key] += 1
        run.calls.append(key)
        if "needs_approval" in result:
            run.waiting.append({"call_id": call.id, **result["needs_approval"]})
        else:
            add_result(run, call.id, result)
    if run.waiting:
        run.status = "waiting"


def normal(arguments: str) -> str:
    """The same request, written with other spaces or another key order, is the same request."""
    try:
        return json.dumps(
            json.loads(arguments or "{}"), sort_keys=True, ensure_ascii=False
        )
    except ValueError:
        return arguments


def add_result(run: Run, call_id: str, result: dict) -> None:
    run.messages.append(
        {"role": "tool", "tool_call_id": call_id, "content": as_text(result)}
    )


def decide(
    run: Run, runs: Runs, db: sqlite3.Connection, person: str, approve: bool
) -> Run:
    """A colleague answers every waiting request. Then the run may continue."""
    if run.status != "waiting":
        raise ValueError(f"run is {run.status}, nothing to decide")
    for item in run.waiting:
        if approve:
            result = pay_refund(
                db, item["order_id"], item["amount"], item["reason"], person
            )
        else:
            result = {"error": "a colleague looked at this and declined the refund"}
        add_result(run, item["call_id"], result)
    run.waiting, run.status = [], "running"
    runs.save(run)
    return run


def message_for(run: Run, db: sqlite3.Connection) -> str:
    """What the customer sees. A stopped run never pretends to be an answer."""
    if run.status == "answered":
        asked = {
            json.loads(call.split(" ", 1)[1]).get("order_id")
            for call in run.calls
            if call.startswith("request_refund {")
        } - {None}
        paid = {
            row["order_id"]: row["amount"]
            for row in db.execute("SELECT * FROM refunds")
        }
        # Whether money moved is read from the database, not from the model's sentence
        facts = [
            f"Refund record for {order}: "
            + (f"{paid[order]} taka" if order in paid else "none")
            for order in sorted(asked)
        ]
        return "\n".join([run.answer, *facts])
    if run.status == "waiting":
        return "Your refund request is with a colleague. We will write to you soon."
    return (
        "I could not finish checking this. A colleague will look at it and write to"
        " you."
    )
