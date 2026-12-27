"""Compare "rebuild everything" with your sync over seven nights."""
import random
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import pick  # noqa: E402

work = pick.load(HERE)
from company import Embedder, Source, Store, make_documents  # noqa: E402


def main():
    rng = random.Random(3)
    documents, store, yours = make_documents(5000), Store(), Embedder()
    rebuild_texts = rebuild_requests = 0
    print(f"{'night':>5}{'changed':>9}{'rebuild embeds':>16}{'your embeds':>13}")
    for night in range(1, 8):
        changed = 0 if night == 1 else rng.randint(5, 40)
        for document in rng.sample(documents, changed):
            document["text"] += f" সংশোধন {night}।"
        before = yours.texts
        work.sync(Source(documents), yours, store, lambda s: None)
        rebuild_texts += len(documents)
        rebuild_requests += -(-len(documents) // 64)
        print(f"{night:5}{changed:9}{len(documents):16,}{yours.texts - before:13,}")
    print(f"total texts: {rebuild_texts:,} and {yours.texts:,}; "
          f"requests: {rebuild_requests} and {yours.requests}")


if __name__ == "__main__":
    main()
