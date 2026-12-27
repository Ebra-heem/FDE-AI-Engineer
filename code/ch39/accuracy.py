"""What may we say about a score? python accuracy.py RIGHT TOTAL [TODAY_RIGHT TODAY_TOTAL]

The second pair is the way the work is done now, counted on the same kind of cases.
"""

import sys
from math import sqrt


def between(right: int, total: int, z: float = 1.96) -> tuple[float, float]:
    """The Wilson interval: where the true share probably is, 19 times out of 20."""
    if not 0 <= right <= total or total == 0:
        raise ValueError("RIGHT must be from 0 to TOTAL, and TOTAL more than 0")
    share = right / total
    middle = share + z * z / (2 * total)
    half = z * sqrt(share * (1 - share) / total + z * z / (4 * total * total))
    size = 1 + z * z / total
    return (middle - half) / size, (middle + half) / size


def sentence(right: int, total: int) -> str:
    low, high = between(right, total)
    return (
        f"{right} of {total} right on our agreed questions. "
        f"On other questions of this kind, expect {low:.0%} to {high:.0%}."
    )


def main(numbers: list[int]) -> None:
    print("the system:", sentence(*numbers[:2]))
    if len(numbers) == 4:
        print("today:     ", sentence(*numbers[2:]))
        ours, today = between(*numbers[:2]), between(*numbers[2:])
        apart = ours[0] > today[1] or today[0] > ours[1]
        print(
            "The difference is clear." if apart else "Too few cases to say who wins."
        )


if __name__ == "__main__":
    if len(sys.argv) not in (3, 5):
        sys.exit(__doc__)
    main([int(x) for x in sys.argv[1:]])
