"""A stand-in model that replays scripted replies and counts the calls."""


class Script:
    def __init__(self, *replies: str):
        self.replies, self.seen = replies, []

    def __call__(self, messages: list[dict]) -> str:
        self.seen.append([dict(message) for message in messages])
        return self.replies[min(len(self.seen), len(self.replies)) - 1]

    @property
    def calls(self) -> int:
        return len(self.seen)
