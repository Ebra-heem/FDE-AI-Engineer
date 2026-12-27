"""Compare small only, large only and your router on the live messages."""
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import pick  # noqa: E402

work = pick.load(HERE)
from models import FakeModel  # noqa: E402
from test_p02 import read, tuning_rows  # noqa: E402


def main():
    live = read("live")
    texts = [m["text"] for m in live]

    def show(name, labels, spent, calls):
        right = sum(a == m["label"] for a, m in zip(labels, live, strict=True))
        print(f"{name:12}{right / len(live):9.1%}{spent:8,}{calls:13}")

    print(f"{'':12}{'accuracy':>9}{'cost':>8}{'large calls':>13}")
    for name, cost in [("small", 1), ("large", 12)]:
        model = FakeModel(name, cost)
        show(name + " only", [model(t)[0] for t in texts], model.spent, model.tries if cost == 12 else 0)
    threshold = work.choose_threshold(tuning_rows(), 0.95)
    small, large = FakeModel("small", 1), FakeModel("large", 12)
    labels = work.classify_all(texts, small, large, threshold, lambda s: None)
    show("your router", labels, small.spent + large.spent, large.tries)
    print(f"threshold from the tuning set: {threshold}")


if __name__ == "__main__":
    main()
