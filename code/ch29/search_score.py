"""Score the search step alone. No chat model and no judge are needed.

Usage: python search_score.py [--save hybrid 4]
Compares three ways to search. --save writes the passages of one of them to
hits-NAME.jsonl, so that the answers can be scored on exactly those passages.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOOK = HERE.parent
DEPTH = 10


def read_jsonl(path: Path) -> list[dict]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def hit(needs: list[str], got: list[str], k: int) -> bool:
    """Is at least one right passage in the top k?"""
    return bool(set(needs) & set(got[:k]))


def recall(needs: list[str], got: list[str], k: int) -> float:
    """Which share of the right passages is in the top k?"""
    return len(set(needs) & set(got[:k])) / len(set(needs))


def reciprocal_rank(needs: list[str], got: list[str]) -> float:
    """1 for a right passage in first place, 1/2 for second, 0 for never."""
    for rank, pid in enumerate(got, 1):
        if pid in needs:
            return 1 / rank
    return 0.0


def mean(values) -> float:
    values = list(values)
    return sum(values) / len(values) if values else 0.0


def cases() -> list[dict]:
    """Golden questions that have an answer, and questions that need two notices."""
    golden = read_jsonl(BOOK / "ch26" / "golden.jsonl")
    single = [
        {"id": c["id"], "question": c["question"], "needs": c["notices"]}
        for c in golden
        if c["notices"]  # nothing can be fetched for a silent question
    ]
    return single + read_jsonl(HERE / "two_part.jsonl")


def searchers() -> dict:
    from embedder import from_environment
    from rerank import LocalReranker
    from retriever import Retriever

    items = read_jsonl(BOOK / "ch26" / "handbook.jsonl")
    plain = Retriever(items, from_environment())
    ordered = Retriever(items, plain.embedder, LocalReranker())
    return {
        "vector": lambda q: [plain.ids[n] for n in plain.by_vector(q, DEPTH)],
        "hybrid": lambda q: plain.search(q, k=DEPTH),
        "rerank": lambda q: ordered.search(q, k=DEPTH),
    }


def table(found: dict[str, dict[str, list[str]]], todo: list[dict]) -> str:
    rows = [f"{'search':8}{'hit@1':>7}{'hit@4':>7}{'recall@4':>10}{'MRR':>7}"]
    for name, got in found.items():
        pairs = [(c["needs"], got[c["id"]]) for c in todo]
        rows.append(
            f"{name:8}{mean(hit(n, g, 1) for n, g in pairs):7.0%}"
            f"{mean(hit(n, g, 4) for n, g in pairs):7.0%}"
            f"{mean(recall(n, g, 4) for n, g in pairs):10.0%}"
            f"{mean(reciprocal_rank(n, g) for n, g in pairs):7.2f}"
        )
    return "\n".join(rows)


def main(args: list[str]) -> None:
    search = searchers()
    if args[:1] == ["--save"]:
        name, k = args[1], int(args[2])
        with (HERE / f"hits-{name}.jsonl").open("w", encoding="utf-8") as out:
            for c in read_jsonl(BOOK / "ch26" / "golden.jsonl"):
                row = {"id": c["id"], "hits": search[name](c["question"])[:k]}
                out.write(json.dumps(row) + "\n")
        return
    todo = cases()
    found = {n: {c["id"]: f(c["question"]) for c in todo} for n, f in search.items()}
    text = json.dumps(found, indent=1)
    (HERE / "search_results.json").write_text(text + "\n", encoding="utf-8")
    single = [c for c in todo if len(c["needs"]) == 1]
    several = [c for c in todo if len(c["needs"]) > 1]
    for title, group in (("one passage", single), ("several passages", several)):
        print(f"{title}: {len(group)} questions\n{table(found, group)}\n")
    for c in todo:
        for name, got in found.items():
            if recall(c["needs"], got[c["id"]], 4) < 1:
                ranks = [
                    got[c["id"]].index(n) + 1 if n in got[c["id"]] else "-"
                    for n in c["needs"]
                ]
                print(f"{name:8}{c['id']} needs {c['needs']} at rank {ranks}")


if __name__ == "__main__":
    main(sys.argv[1:])
