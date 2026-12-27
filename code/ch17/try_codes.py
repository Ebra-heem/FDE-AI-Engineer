"""Can each lane find a parcel by its number, written the way people write it?"""
import sys

from embedder import from_environment
from keyword_search import code_lane
from make_parcels import parcels
from retriever import Retriever

BANGLA = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
STYLES = {"PO-77140 as stored": lambda c: f"{c} এর কী অবস্থা",
          "PO-77140? with a mark": lambda c: f"What happened to {c}?",
          "po-77140 small letters": lambda c: f"{c.lower()} kothay",
          "PO-৭৭১৪০ Bangla digits": lambda c: f"{c.translate(BANGLA)} কোথায়?"}


def first_try(question: str, texts: list[str]) -> list[int]:
    """The obvious version: split on spaces, look for the piece."""
    tokens = [t.lower() for t in question.split() if any(c.isdigit() for c in t)]
    return [n for n, text in enumerate(texts) if any(t in text.lower() for t in tokens)]


def main() -> int:
    items = parcels()
    retriever = Retriever(items, from_environment())
    print(f"{'question style':<26} {'vector':>6} {'first try':>9} {'code lane':>9}   (of {len(items)})")
    for name, ask in STYLES.items():
        found = [0, 0, 0]
        for number, item in enumerate(items):
            question = ask(item["text"].split(":")[0])
            found[0] += number in retriever.by_vector(question, 4)
            found[1] += number in first_try(question, retriever.texts)
            found[2] += number in code_lane(question, retriever.texts)
        print(f"{name:<26} {found[0]:>6} {found[1]:>9} {found[2]:>9}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
