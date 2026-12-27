"""Stand-in for the assistant under test. Its answers change a little from run to run."""
import json
from pathlib import Path

DATA = Path(__file__).parent / "data"


def questions() -> list[dict]:
    lines = (DATA / "questions.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


class Assistant:
    """ask(prompt, question_id) returns the next saved answer and counts the call."""

    def __init__(self, answers: dict[str, dict[str, list[str]]] | None = None):
        self._answers = answers or json.loads((DATA / "answers.json").read_text(encoding="utf-8"))
        self.calls: list[tuple[str, str]] = []

    def ask(self, prompt: str, question_id: str) -> str:
        saved = self._answers[prompt][question_id]
        turn = self.calls.count((prompt, question_id))
        self.calls.append((prompt, question_id))
        return saved[turn % len(saved)]
