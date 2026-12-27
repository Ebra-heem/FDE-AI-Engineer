"""Teach a small model facts, then a habit, and measure both.

Usage: python experiment.py facts [epochs]
       python experiment.py refusals [epochs]    facts, plus "I do not know"
       python experiment.py tickets [epochs]
Environment: BASE_MODEL, a folder or name; default Qwen/Qwen3-0.6B
Writes results/NAME.json.
"""

import json
import os
import random
import re
import sys
import time
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from lora import add_lora
from make_data import FEES

HERE = Path(__file__).resolve().parent
BASE = os.environ.get("BASE_MODEL", "Qwen/Qwen3-0.6B")

FACTS = (
    "You are the help desk of Nabadiganta University. Answer in one short "
    "sentence. If you do not know the answer, say: I do not know."
)


def with_list(raise_by: int = 0) -> str:
    """The same prompt, plus the current price list."""
    fees = [f"{name}: {fee + raise_by}" for name, fee in FEES.items()]
    title = "\nUse only this list of workshop fees, in taka:\n"
    return FACTS + title + "\n".join(fees)


SHORT = "Give the ticket code."
LONG = """Read a customer message and reply with one code only.
R1: the customer waits for money back after a return or a cancelled order
R2: the item is wrong, broken, incomplete, or should be exchanged
D1: the parcel is late, lost, or its tracking does not move
D2: change the address, phone, receiver, time or place of delivery
P1: a problem while paying, a double charge, a wrong total, a coupon
A1: login, password, or the account itself
A late parcel that the customer threatens to cancel is D1."""


def read(name: str) -> list[dict]:
    text = (HERE / "data" / name).read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines()]


class Student:
    def __init__(self):
        self.words = AutoTokenizer.from_pretrained(BASE)
        self.model = AutoModelForCausalLM.from_pretrained(BASE, dtype=torch.float32)

    def prompt(self, system: str, ask: str) -> str:
        talk = [
            {"role": "system", "content": system},
            {"role": "user", "content": ask},
        ]
        return self.words.apply_chat_template(
            talk, tokenize=False, add_generation_prompt=True, enable_thinking=False
        )

    @torch.no_grad()
    def answer(self, system: str, ask: str) -> str:
        self.model.eval()
        ids = self.words(self.prompt(system, ask), return_tensors="pt")
        out = self.model.generate(**ids, max_new_tokens=40, do_sample=False)
        new = out[0, ids["input_ids"].shape[1] :]
        return self.words.decode(new, skip_special_tokens=True).strip()

    def train(self, system: str, rows: list[dict], epochs: int) -> None:
        weights = add_lora(self.model)
        count = sum(w.numel() for w in weights)
        print(f"training {count:,} of {self.model.num_parameters():,} weights")
        best = torch.optim.AdamW(weights, lr=5e-4)
        self.model.train()
        for epoch in range(epochs):
            random.Random(epoch).shuffle(rows)
            total = 0.0
            for start in range(0, len(rows), 8):
                loss = self.loss(system, rows[start : start + 8])
                loss.backward()
                best.step()
                best.zero_grad()
                total += loss.item()
            print(f"epoch {epoch + 1}: loss {total * 8 / len(rows):.3f}", flush=True)

    def loss(self, system: str, batch: list[dict]) -> torch.Tensor:
        """Only the answer is graded, not the question."""
        pairs = []
        for row in batch:
            ask = self.words(self.prompt(system, row["ask"]))["input_ids"]
            end = self.words(row["answer"] + "<|im_end|>")["input_ids"]
            pairs.append((ask + end, [-100] * len(ask) + end))
        size = max(len(ids) for ids, _ in pairs)
        ids = [i + [self.words.pad_token_id] * (size - len(i)) for i, _ in pairs]
        labels = [t + [-100] * (size - len(t)) for _, t in pairs]
        mask = [[1] * len(i) + [0] * (size - len(i)) for i, _ in pairs]
        return self.model(
            input_ids=torch.tensor(ids),
            attention_mask=torch.tensor(mask),
            labels=torch.tensor(labels),
        ).loss


def grade_fact(row: dict, said: str) -> str:
    numbers = re.findall(r"\d+", said.replace(",", ""))
    if row["known"]:
        right = re.findall(r"\d+", row["answer"])[0]
        return "right" if numbers == [right] else "wrong"
    return "invented" if numbers else "no number"


def grade_ticket(row: dict, said: str) -> str:
    return "right" if said == row["answer"] else "wrong"


def exam(student: Student, system: str, rows: list[dict], grade) -> dict:
    said = [student.answer(system, r["ask"]) for r in rows]
    marks = [grade(r, s) for r, s in zip(rows, said)]
    count = {m: marks.count(m) for m in sorted(set(marks))}
    size = len(student.words(system)["input_ids"])
    answers = [[r["ask"], s, m] for r, s, m in zip(rows, said, marks)]
    return {"count": count, "system_tokens": size, "answers": answers}


def main(name: str, epochs: int) -> None:
    torch.manual_seed(30)
    student, result, started = Student(), {}, time.monotonic()
    train, test = read(f"{name}_train.jsonl"), read(f"{name}_test.jsonl")
    if name != "tickets":
        result["before"] = exam(student, FACTS, test, grade_fact)
        result["list in prompt"] = exam(student, with_list(), test, grade_fact)
        student.train(FACTS, train, epochs)
        result["trained"] = exam(student, FACTS, test, grade_fact)
        raised = [
            r | {"answer": f"{FEES[n] + 500} taka."}
            for r in test
            for n in FEES
            if r["known"] and n in r["ask"]
        ]
        result["trained, new list in prompt"] = exam(
            student, with_list(500), raised, grade_fact
        )
    else:
        result["short prompt"] = exam(student, SHORT, test, grade_ticket)
        result["long prompt"] = exam(student, LONG, test, grade_ticket)
        student.train(SHORT, train, epochs)
        result["trained, short prompt"] = exam(student, SHORT, test, grade_ticket)
    result["minutes"] = round((time.monotonic() - started) / 60, 1)
    (HERE / "results").mkdir(exist_ok=True)
    text = json.dumps(result, ensure_ascii=False, indent=1)
    (HERE / "results" / f"{name}.json").write_text(text + "\n", encoding="utf-8")
    for step, part in result.items():
        if step != "minutes":
            print(f"{step}: {part['count']}, prompt {part['system_tokens']} tokens")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 8)
