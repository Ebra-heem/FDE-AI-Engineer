"""Does a router pay for itself? Usage: python savings.py SHARE_SENT_TO_SMALL"""

import sys

from money import cost

ANSWER = {"input": 1000, "output": 150}  # tokens; use the averages from your own log
ROUTER = {"input": 93, "output": 7}

if __name__ == "__main__":
    share = float(sys.argv[1])
    small, large = cost("small", **ANSWER), cost("large", **ANSWER)
    router = cost("small", **ROUTER)
    routed = share * small + (1 - share) * large + router
    print(f"always large  {large:>7,} micro-dollars an answer")
    print(f"with router   {routed:>7,.0f}  ({routed / large - 1:+.0%})")
    print(
        f"break-even    {router / (large - small):.1%} of questions must go to small"
    )
