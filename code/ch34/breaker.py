"""Stop asking a model that is clearly down, and look again after a while."""

import time


class Breaker:
    def __init__(self, failures: int = 3, rest: float = 30, clock=time.monotonic):
        self.failures, self.rest, self.clock = failures, rest, clock
        self.count, self.open_until = 0, 0.0

    def allows(self) -> bool:
        """After the rest, one call may try; the others keep waiting for its result."""
        if self.count < self.failures:
            return True
        if self.clock() < self.open_until:
            return False
        self.open_until = self.clock() + self.rest
        return True

    def good(self) -> None:
        self.count = 0

    def bad(self) -> None:
        self.count += 1
        self.open_until = self.clock() + self.rest
