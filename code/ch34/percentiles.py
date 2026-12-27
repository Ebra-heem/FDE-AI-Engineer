"""Choose a deadline from the waits in your own log. Usage: python percentiles.py waits.txt"""

import math
import sys
from pathlib import Path


def percentile(values: list[float], share: float) -> float:
    """The smallest value that at least `share` of all values do not pass."""
    ordered = sorted(values)
    return ordered[math.ceil(len(ordered) * share / 100) - 1]


if __name__ == "__main__":
    waits = [float(x) for x in Path(sys.argv[1]).read_text().split()]
    print(f"{len(waits)} calls, average {sum(waits) / len(waits):.1f} s")
    for share in (50, 95, 99):
        print(f"p{share}: {percentile(waits, share):.1f} s")
    for deadline in (2, 3, 5, 8):
        lost = sum(w > deadline for w in waits)
        print(f"deadline {deadline} s: {lost} of {len(waits)} calls would be cut")
