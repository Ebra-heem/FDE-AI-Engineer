"""Project 4: find the right rule quickly, show the proof, and never leak a document."""


class Index:
    def __init__(self, documents: list[dict]):
        """documents: [{"id", "groups": [...], "text"}]. Do the slow work here, once."""
        raise NotImplementedError

    def search(self, question: str, groups: list[str], k: int = 3) -> list[str]:
        """The ids of the best k documents that share a group with the asker, best first.

        A document that has no word in common with the question is not a result.
        """
        raise NotImplementedError

    def answer(self, question: str, groups: list[str]) -> dict:
        """{"status": "found", "source": id, "quote": sentence copied from that document}
        or {"status": "not_found"} when the best document covers too little of the question.
        """
        raise NotImplementedError
