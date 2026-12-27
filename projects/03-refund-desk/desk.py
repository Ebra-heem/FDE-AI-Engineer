"""The shop's side of the desk: orders and the payment ledger. Do not change this file."""
ORDERS = {
    "SD-10233": {"customer": "C-1", "amount": 1850},
    "SD-20418": {"customer": "C-1", "amount": 990},
    "SD-31007": {"customer": "C-2", "amount": 2400},
    "SD-40555": {"customer": "C-2", "amount": 18500},
    "SD-50101": {"customer": "C-3", "amount": 650},
}
REASONS = {"damaged", "wrong_item", "late", "changed_mind"}


class Ledger:
    """pay() is safe to repeat with the same key: the money leaves once per key."""

    def __init__(self, timeouts: int = 0):
        self.payments: dict[str, tuple[str, int]] = {}
        self.calls = 0
        self._timeouts = timeouts

    def refunded(self, order_id: str) -> bool:
        return any(paid == order_id for paid, _ in self.payments.values())

    def pay(self, key: str, order_id: str, amount: int) -> None:
        self.calls += 1
        self.payments.setdefault(key, (order_id, amount))
        if self._timeouts > 0:  # the money has left, but the answer never reached us
            self._timeouts -= 1
            raise TimeoutError("no answer from the payment service")

    @property
    def total(self) -> int:
        return sum(amount for _, amount in self.payments.values())
