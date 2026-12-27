"""Project 1: send every notice to the model in as few requests as possible."""
from tokens import count_tokens


def plan(notices: list[dict], instruction_tokens: int, limit: int, reply_tokens: int) -> dict:
    """Decide which notices travel together in one request.

    One request holds the instruction once, then some notices. A notice needs
    count_tokens(body) + reply_tokens. A request must never go over `limit`.

    Return {"batches": [[id, ...], ...],   # what to send
            "same_as": {id: first_id},     # same text apart from spaces: not sent again
            "too_long": [id, ...]}         # can never fit: a person must look at it
    """
    raise NotImplementedError
