"""Keep the golden set honest: check it, send it to an expert, record approvals.

Usage: python golden.py check
       python golden.py sheet review.csv             cases that need a signature
       python golden.py sign review.csv "Registrar's office"
       python golden.py split                         new cases only, 60/40
       python golden.py add bl hard H-08 "a question that failed in production"
"""

import csv
import datetime
import hashlib
import json
import random
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

from clean import HERE, by_pattern, read_jsonl

LANGS, KINDS = {"bn", "en", "bl"}, {"easy", "hard", "silent"}
FILE = HERE / "golden.jsonl"


def notices(folder: Path = HERE) -> dict[str, str]:
    return {n["id"]: n["text"] for n in read_jsonl(folder / "handbook.jsonl")}


def save(cases: list[dict], file: Path = FILE) -> None:
    lines = [json.dumps(c, ensure_ascii=False) + "\n" for c in cases]
    file.write_text("".join(lines), encoding="utf-8")


def fingerprint(case: dict, texts: dict[str, str]) -> str:
    """What the expert signed: the case and the notices it rests on."""
    signed = [case[k] for k in ("question", "expected", "must")]
    signed += [texts.get(n, "missing") for n in case["notices"]]
    text = json.dumps(signed, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def approved(case: dict, texts: dict[str, str]) -> bool:
    return (case.get("approval") or {}).get("seal") == fingerprint(case, texts)


def problems(cases: list[dict], texts: dict[str, str]) -> list[str]:
    found = []
    for cid, n in Counter(c["id"] for c in cases).items():
        if n > 1:
            found.append(f"{cid}: id used {n} times")
    for c in cases:
        cid = c["id"]
        if c["lang"] not in LANGS or c["kind"] not in KINDS:
            found.append(f"{cid}: unknown lang or kind")
        if (c["kind"] == "silent") == bool(c["notices"]):
            found.append(f"{cid}: silent cases name no notice, all others name one")
        if not c["expected"] or not c["must"]:
            found.append(f"{cid}: no expected answer or no must")
        if gone := [n for n in c["notices"] if n not in texts]:
            found.append(f"{cid}: notice {gone} no longer exists")
        if hits := by_pattern(c["question"] + " " + c["expected"]):
            found.append(f"{cid}: personal data left: {[kind for kind, _ in hits]}")
        if not c.get("approval"):
            found.append(f"{cid}: not signed")
        elif not approved(c, texts):
            found.append(f"{cid}: changed after {c['approval']['by']} signed it")
        if c.get("split") not in ("tune", "final"):
            found.append(f"{cid}: no split yet")
    for a in cases:
        for b in cases:
            if (a.get("split"), b.get("split")) != ("tune", "final"):
                continue
            if shared := set(a["notices"]) & set(b["notices"]):
                found.append(
                    f"{a['id']} and {b['id']}: {shared} in tune and in final"
                )
            likeness = SequenceMatcher(None, a["question"], b["question"]).ratio()
            if likeness > 0.8:
                found.append(f"{a['id']} and {b['id']}: almost the same question")
    return found


def split(cases: list[dict], seed: int = 26) -> None:
    """Give each new case a side once. Signed or not, old cases never move."""
    side = {n: c["split"] for c in cases for n in c["notices"] if c.get("split")}
    rng = random.Random(seed)
    for kind in sorted(KINDS):
        new = [c for c in cases if c["kind"] == kind and not c.get("split")]
        rng.shuffle(new)
        for i, case in enumerate(new):
            draw = "final" if i < round(len(new) * 0.4) else "tune"
            known = [side[n] for n in case["notices"] if n in side]
            case["split"] = known[0] if known else draw  # one notice, one side
            side |= {n: case["split"] for n in case["notices"]}


def add(
    cases: list[dict], lang: str, kind: str, about: list[str], question: str
) -> dict:
    """A production failure becomes an unsigned draft in tune, because we have
    seen it. Final cases on the same notice are spent, so they move with it."""
    for c in cases:
        if set(c["notices"]) & set(about):
            c["split"] = "tune"
    number = max(int(c["id"].split("-")[1]) for c in cases) + 1
    case = {"id": f"G-{number:02}", "lang": lang, "kind": kind, "question": question}
    case |= {"expected": "", "notices": about, "source": "production", "must": []}
    case |= {"split": "tune", "approval": None}
    cases.append(case)
    return case


def write_sheet(cases: list[dict], texts: dict[str, str], path: Path) -> int:
    """A CSV that Excel opens with Bangla intact (utf-8-sig)."""
    waiting = [c for c in cases if not approved(c, texts)]
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        out = csv.writer(file)
        out.writerow(
            ["id", "seal", "question", "expected", "notice", "ok", "comment"]
        )
        for c in waiting:
            basis = (
                " | ".join(texts[n] for n in c["notices"]) or "(not in the notices)"
            )
            seal = fingerprint(c, texts)
            out.writerow([c["id"], seal, c["question"], c["expected"], basis, "", ""])
    return len(waiting)


def sign(cases: list[dict], texts: dict[str, str], path: Path, by: str) -> list[str]:
    """Accept only rows marked yes whose case is still what the expert read."""
    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = {row["id"]: row for row in csv.DictReader(file)}
    notes = []
    for c in cases:
        row = rows.get(c["id"])
        if row is None:
            continue
        seal = fingerprint(c, texts)
        if row["ok"].strip().lower() != "yes":
            notes.append(f"{c['id']}: not signed. {row['comment']}")
        elif row["seal"] != seal:
            notes.append(
                f"{c['id']}: not signed. It changed after the sheet was made"
            )
        else:
            today = datetime.date.today().isoformat()
            c["approval"] = {"by": by, "date": today, "seal": seal}
    return notes


def main(args: list[str]) -> int:
    cases, texts = read_jsonl(FILE), notices()
    match args:
        case ["check"]:
            for side in ("tune", "final"):
                mine = [c for c in cases if c.get("split") == side]
                kinds = dict(sorted(Counter(c["kind"] for c in mine).items()))
                langs = dict(sorted(Counter(c["lang"] for c in mine).items()))
                print(f"{side:<6}{len(mine):>3}  {kinds}  {langs}")
            found = problems(cases, texts)
            print("\n".join(found) if found else "golden set is ready")
            return 1 if found else 0
        case ["sheet", path]:
            print(f"{write_sheet(cases, texts, Path(path))} cases to sign in {path}")
        case ["sign", path, by]:
            print("\n".join(sign(cases, texts, Path(path), by)) or "all rows signed")
            save(cases)
        case ["split"]:
            split(cases)
            save(cases)
        case ["add", lang, kind, *about, question]:
            new = add(cases, lang, kind, about, question)
            print(f"{new['id']} added to tune; write its expected answer and must")
            save(cases)
        case _:
            print(__doc__)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
