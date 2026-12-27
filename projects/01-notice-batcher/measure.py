"""Compare one request per notice with your plan. SOLUTION=1 measures the reference."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import pick  # noqa: E402

work = pick.load(HERE)
from tokens import count_tokens  # noqa: E402

INSTRUCTION, LIMIT, REPLY = 300, 2000, 40


def main():
    notices = json.loads((HERE / "data/notices.json").read_text(encoding="utf-8"))
    size = {n["id"]: count_tokens(n["body"]) for n in notices}
    result = work.plan(notices, INSTRUCTION, LIMIT, REPLY)
    fits = [i for i, tokens in size.items() if tokens + REPLY <= LIMIT - INSTRUCTION]
    sent = [i for batch in result["batches"] for i in batch]
    print(f"{'':14}{'requests':>9}{'input tokens':>14}")
    print(f"{'one by one':14}{len(fits):9}{len(fits) * INSTRUCTION + sum(size[i] for i in fits):14,}")
    print(f"{'your plan':14}{len(result['batches']):9}"
          f"{len(result['batches']) * INSTRUCTION + sum(size[i] for i in sent):14,}")
    print(f"repeats: {len(result['same_as'])}   for a person: {result['too_long']}")


if __name__ == "__main__":
    main()
